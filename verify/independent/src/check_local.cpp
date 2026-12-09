#include "mancala_common.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <mutex>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace mancala;

namespace {

struct Options {
    std::string dir;
    std::string log_path = "check_local.log";
    int threads = 4;
    double mem_gb = 4.0;
    int from_n = 0;
    int to_n = -1; // -1 means max n in manifest
    int max_errors_per_block = 5;
    bool resume = true;
};

void print_usage(const char* prog) {
    std::cerr << "Usage: " << prog
              << " --dir <table_dir> [--log <log_file>] [--threads <T>] [--mem-gb <GB>]"
              << " [--from-n <N0>] [--to-n <N1>] [--max-errors <K>] [--no-resume]\n";
}

bool parse_args(int argc, char** argv, Options& opt) {
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if ((a == "--dir" || a == "-d") && i + 1 < argc) {
            opt.dir = argv[++i];
        } else if ((a == "--log" || a == "-l") && i + 1 < argc) {
            opt.log_path = argv[++i];
        } else if ((a == "--threads" || a == "-t") && i + 1 < argc) {
            opt.threads = std::atoi(argv[++i]);
        } else if ((a == "--mem-gb" || a == "--max-mem-gb" || a == "-m") && i + 1 < argc) {
            opt.mem_gb = std::atof(argv[++i]);
        } else if (a == "--from-n" && i + 1 < argc) {
            opt.from_n = std::atoi(argv[++i]);
        } else if (a == "--to-n" && i + 1 < argc) {
            opt.to_n = std::atoi(argv[++i]);
        } else if (a == "--max-errors" && i + 1 < argc) {
            opt.max_errors_per_block = std::atoi(argv[++i]);
        } else if (a == "--no-resume") {
            opt.resume = false;
        } else if (!a.empty() && a[0] != '-' && opt.dir.empty()) {
            opt.dir = a;
        } else {
            return false;
        }
    }
    if (opt.dir.empty()) return false;
    if (opt.threads < 1) opt.threads = 1;
    if (opt.mem_gb <= 0.0) return false;
    if (opt.from_n < 0) return false;
    if (opt.max_errors_per_block < 1) opt.max_errors_per_block = 1;
    return true;
}

inline int block_key(int A, int B) {
    return A * 100 + B;
}

struct CachedBlock {
    int n = 0;
    int A = 0;
    int B = 0;
    uint64_t positions = 0;
    uint64_t expected_bytes = 0;
    bool load_ok = false;
    bool manifest_ok = false;
    std::vector<std::string> errors;
    uint64_t actual_wins = 0;
    std::string actual_sha256;
    std::string path_used;
    std::vector<uint8_t> data;
    uint64_t last_used_tick = 0;
};

struct MismatchRecord {
    uint64_t idx = 0;
    Tuple6 a{};
    Tuple6 b{};
    uint8_t recorded = 0;
    uint8_t expected = 0;
};

// 区画 (A, B) (A>=1, B>=1) から1手で到達しうる行き先区画 (dst_A, dst_B) をすべて列挙する
std::vector<std::pair<int, int>> get_destination_blocks(int A, int B) {
    std::set<std::pair<int, int>> dsts;
    if (A >= 1 && B >= 1) {
        for (int hole = 0; hole < 6; ++hole) {
            for (int k = 1; k <= A; ++k) {
                // hole から k 個配るときのゴール通過数と相手陣加算数を計算
                int goals = 0;
                int added_b = 0;
                for (int j = 1; j <= k; ++j) {
                    int p = (hole + j) % 14;
                    if (p == 6 || p == 13) {
                        ++goals;
                    } else if (p >= 7 && p <= 12) {
                        ++added_b;
                    }
                }
                int Ap = A - goals - added_b;
                int Bp = B + added_b;
                bool same = ((hole + k) % 7 == 6);
                if (same) {
                    dsts.insert({Ap, Bp});
                } else {
                    dsts.insert({Bp, Ap});
                }
            }
        }
    }
    return std::vector<std::pair<int, int>>(dsts.begin(), dsts.end());
}

// 既存ログから status=PASS で完了済みの区画キーを読み取る（改行で終わる完全な行のみ対象）
struct ResumeState {
    std::unordered_set<int> passed_keys;
    uint64_t resumed_positions = 0;
};

ResumeState load_resume_log(const std::filesystem::path& log_path) {
    ResumeState st;
    std::error_code ec;
    if (!std::filesystem::exists(log_path, ec)) return st;

    std::ifstream ifs(log_path, std::ios::binary);
    if (!ifs) return st;

    std::string content((std::istreambuf_iterator<char>(ifs)),
                        std::istreambuf_iterator<char>());
    size_t pos = 0;
    while (pos < content.size()) {
        size_t nl = content.find('\n', pos);
        if (nl == std::string::npos) {
            // 改行で終わっていない末尾の不完全行は無視する
            break;
        }
        std::string line = content.substr(pos, nl - pos);
        pos = nl + 1;
        if (!line.empty() && line.back() == '\r') line.pop_back();

        if (line.rfind("BLOCK\t", 0) != 0) continue;
        if (line.find("\tstatus=PASS") == std::string::npos) continue;

        int A = -1, B = -1;
        uint64_t positions = 0;
        size_t start = 0;
        while (start < line.size()) {
            size_t tab = line.find('\t', start);
            std::string tok = (tab == std::string::npos) ? line.substr(start)
                                                         : line.substr(start, tab - start);
            if (tok.rfind("A=", 0) == 0) {
                A = std::atoi(tok.c_str() + 2);
            } else if (tok.rfind("B=", 0) == 0) {
                B = std::atoi(tok.c_str() + 2);
            } else if (tok.rfind("positions=", 0) == 0) {
                parse_uint64_strict(tok.substr(10), positions);
            }
            if (tab == std::string::npos) break;
            start = tab + 1;
        }
        if (A >= 0 && B >= 0) {
            int key = block_key(A, B);
            if (st.passed_keys.insert(key).second) {
                st.resumed_positions += positions;
            }
        }
    }
    return st;
}

class BlockCache {
public:
    BlockCache(std::filesystem::path base_dir,
               const std::unordered_map<int, ManifestEntry>& manifest_map,
               uint64_t max_budget_bytes,
               int io_threads)
        : base_dir_(std::move(base_dir)),
          manifest_map_(manifest_map),
          max_budget_bytes_(max_budget_bytes),
          io_threads_(std::max(1, std::min(io_threads, 4))) {}

    // 指定された区画リストをメモリ上に揃える（不要な古い区画は budget_bytes 内に収まるよう LRU で解放）
    void prepare_blocks(const std::vector<std::pair<int, int>>& required,
                        uint64_t override_budget_bytes = UINT64_MAX) {
        uint64_t effective_budget = (override_budget_bytes == UINT64_MAX)
                                        ? max_budget_bytes_
                                        : override_budget_bytes;
        std::unordered_set<int> req_keys;
        uint64_t newly_needed_bytes = 0;
        std::vector<std::pair<int, int>> missing;

        for (const auto& ab : required) {
            int key = block_key(ab.first, ab.second);
            if (!req_keys.insert(key).second) continue;
            auto it = cache_.find(key);
            if (it == cache_.end()) {
                uint64_t pos = COMB.N6(ab.first) * COMB.N6(ab.second);
                uint64_t bytes = (pos + 7u) / 8u;
                newly_needed_bytes += bytes;
                missing.push_back(ab);
            }
        }

        // required に含まれないキャッシュ済み区画を LRU 順に解放してメモリ枠を空ける
        if (current_bytes_ + newly_needed_bytes > effective_budget) {
            std::vector<std::pair<uint64_t, int>> evict_candidates;
            for (const auto& kv : cache_) {
                if (req_keys.find(kv.first) == req_keys.end()) {
                    evict_candidates.push_back({kv.second->last_used_tick, kv.first});
                }
            }
            std::sort(evict_candidates.begin(), evict_candidates.end());

            for (const auto& cand : evict_candidates) {
                if (current_bytes_ + newly_needed_bytes <= effective_budget) break;
                auto it = cache_.find(cand.second);
                if (it != cache_.end()) {
                    current_bytes_ -= it->second->data.size();
                    cache_.erase(it);
                }
            }
        }

        // 未ロードの区画を並列ロード＋解凍＋SHA-256・wins 検証
        if (!missing.empty()) {
            std::vector<std::shared_ptr<CachedBlock>> loaded(missing.size());
            std::atomic<size_t> next_idx{0};
            int workers = std::min<int>(io_threads_, static_cast<int>(missing.size()));

            auto load_one = [&](size_t idx) {
                int A = missing[idx].first;
                int B = missing[idx].second;
                loaded[idx] = load_and_verify_block(A, B);
            };

            if (workers <= 1) {
                for (size_t i = 0; i < missing.size(); ++i) load_one(i);
            } else {
                std::vector<std::thread> pool;
                pool.reserve(static_cast<size_t>(workers));
                for (int w = 0; w < workers; ++w) {
                    pool.emplace_back([&]() {
                        while (true) {
                            size_t idx = next_idx.fetch_add(1);
                            if (idx >= missing.size()) break;
                            load_one(idx);
                        }
                    });
                }
                for (auto& th : pool) th.join();
            }

            for (const auto& blk : loaded) {
                int key = block_key(blk->A, blk->B);
                current_bytes_ += blk->data.size();
                cache_[key] = blk;
            }
        }

        // LRU タイムスタンプ更新
        ++tick_;
        for (int key : req_keys) {
            auto it = cache_.find(key);
            if (it != cache_.end()) {
                it->second->last_used_tick = tick_;
            }
        }
    }

    std::shared_ptr<CachedBlock> get(int A, int B) const {
        auto it = cache_.find(block_key(A, B));
        if (it == cache_.end()) return nullptr;
        return it->second;
    }

    bool contains(int A, int B) const {
        return cache_.find(block_key(A, B)) != cache_.end();
    }

    uint64_t current_bytes() const { return current_bytes_; }

private:
    std::filesystem::path base_dir_;
    const std::unordered_map<int, ManifestEntry>& manifest_map_;
    uint64_t max_budget_bytes_ = 0;
    int io_threads_ = 1;
    uint64_t current_bytes_ = 0;
    uint64_t tick_ = 0;
    std::unordered_map<int, std::shared_ptr<CachedBlock>> cache_;

    std::shared_ptr<CachedBlock> load_and_verify_block(int A, int B) const {
        auto blk = std::make_shared<CachedBlock>();
        blk->n = A + B;
        blk->A = A;
        blk->B = B;
        blk->positions = COMB.N6(A) * COMB.N6(B);
        blk->expected_bytes = (blk->positions + 7u) / 8u;

        auto mit = manifest_map_.find(block_key(A, B));
        bool in_manifest = (mit != manifest_map_.end());
        if (!in_manifest) {
            blk->errors.push_back("Missing entry in manifest.tsv for (" +
                                  std::to_string(A) + "," + std::to_string(B) + ")");
        } else {
            const auto& me = mit->second;
            if (me.positions != blk->positions) {
                blk->errors.push_back("Manifest positions mismatch: got " +
                                      std::to_string(me.positions) + ", expected " +
                                      std::to_string(blk->positions));
            }
            if (me.bytes != blk->expected_bytes) {
                blk->errors.push_back("Manifest bytes mismatch: got " +
                                      std::to_string(me.bytes) + ", expected " +
                                      std::to_string(blk->expected_bytes));
            }
        }

        std::string io_err;
        if (!read_block_file(base_dir_, blk->n, A, B, blk->expected_bytes,
                             blk->data, blk->path_used, io_err)) {
            blk->load_ok = false;
            blk->errors.push_back(io_err);
            blk->manifest_ok = false;
            return blk;
        }
        blk->load_ok = true;

        if (!check_unused_bits_zero(blk->data.data(), blk->positions, blk->data.size())) {
            blk->errors.push_back("Non-zero unused padding bits in last byte");
        }

        blk->actual_wins = count_wins(blk->data.data(), blk->positions);
        blk->actual_sha256 = sha256_hex(blk->data.data(), blk->data.size());

        if (in_manifest) {
            const auto& me = mit->second;
            if (me.wins != blk->actual_wins) {
                blk->errors.push_back("Manifest wins mismatch: manifest=" +
                                      std::to_string(me.wins) + ", actual=" +
                                      std::to_string(blk->actual_wins));
            }
            if (me.sha256 != blk->actual_sha256) {
                blk->errors.push_back("Manifest sha256 mismatch: manifest=" +
                                      me.sha256 + ", actual=" + blk->actual_sha256);
            }
        }

        blk->manifest_ok = blk->errors.empty();
        return blk;
    }
};

struct PrecompRowMove {
    const uint8_t* dst_bits = nullptr;
    uint64_t ra_ap = 0;
    uint64_t N6_Ap = 0;
    uint64_t N6_Bp = 0;
    uint64_t ra_ap_mul_N6Bp = 0;
    Tuple6 delta_b{};
    int Bp = 0;
    int added_b = 0;
    bool same_turn = false;
    uint8_t win_target_bit = 0;
};

} // namespace

int main(int argc, char** argv) {
    Options opt;
    if (!parse_args(argc, argv, opt)) {
        print_usage(argv[0]);
        return 1;
    }

    auto t_global_start = std::chrono::steady_clock::now();

    std::filesystem::path base_dir(opt.dir);
    std::filesystem::path log_path(opt.log_path);
    if (log_path.has_parent_path()) {
        std::error_code ec;
        std::filesystem::create_directories(log_path.parent_path(), ec);
    }

    ResumeState resume_state;
    bool need_leading_newline = false;
    if (opt.resume) {
        resume_state = load_resume_log(log_path);
        std::error_code ec;
        if (std::filesystem::exists(log_path, ec) && std::filesystem::file_size(log_path, ec) > 0) {
            std::ifstream tail_ifs(log_path, std::ios::binary);
            if (tail_ifs) {
                tail_ifs.seekg(-1, std::ios::end);
                char last_ch = '\n';
                tail_ifs.get(last_ch);
                if (last_ch != '\n') need_leading_newline = true;
            }
        }
    }

    std::ofstream log_ofs(log_path, std::ios::binary | (opt.resume ? std::ios::app : std::ios::trunc));
    if (!log_ofs) {
        std::cerr << "Error: cannot open log file: " << opt.log_path << "\n";
        return 1;
    }
    if (need_leading_newline) {
        log_ofs << "\n";
    }

    // 1. manifest.tsv の読み込みと構造検査
    std::vector<ManifestEntry> manifest_entries;
    std::string manifest_err;
    if (!read_manifest(base_dir / "manifest.tsv", manifest_entries, manifest_err)) {
        std::string msg = "ERROR\ttype=MANIFEST_PARSE\tdetail=" + manifest_err + "\n"
                          "SUMMARY\tRESULT=FAIL\n";
        std::cerr << msg;
        log_ofs << msg;
        log_ofs.flush();
        return 1;
    }
    if (manifest_entries.empty()) {
        std::string msg = "ERROR\ttype=MANIFEST_EMPTY\tdetail=No block entries in manifest.tsv\n"
                          "SUMMARY\tRESULT=FAIL\n";
        std::cerr << msg;
        log_ofs << msg;
        log_ofs.flush();
        return 1;
    }

    int max_manifest_n = manifest_entries.back().n;
    if (opt.to_n < 0) {
        opt.to_n = max_manifest_n;
    }
    if (opt.from_n > opt.to_n || opt.to_n > MAX_STONES_SUPPORTED) {
        std::cerr << "Error: invalid layer range [" << opt.from_n << ", " << opt.to_n << "]\n";
        return 1;
    }

    std::unordered_map<int, ManifestEntry> manifest_map;
    uint64_t global_manifest_errors = 0;
    for (const auto& me : manifest_entries) {
        uint64_t exp_pos = COMB.N6(me.A) * COMB.N6(me.B);
        uint64_t exp_bytes = (exp_pos + 7u) / 8u;
        if (me.positions != exp_pos || me.bytes != exp_bytes || me.wins > exp_pos) {
            ++global_manifest_errors;
            log_ofs << "ERROR\tn=" << me.n << "\tA=" << me.A << "\tB=" << me.B
                    << "\ttype=MANIFEST_META\tdetail=Invalid positions/bytes/wins in manifest row\n";
        }
        manifest_map[block_key(me.A, me.B)] = me;
    }

    // メモリ上限の 92% を区画キャッシュ予算とし、残りをスレッド・入出力バッファ用に確保
    uint64_t max_budget_bytes = static_cast<uint64_t>(opt.mem_gb * 1000000000.0 * 0.92);
    BlockCache cache(base_dir, manifest_map, max_budget_bytes, opt.threads);

    uint64_t checked_blocks = 0;
    uint64_t skipped_blocks = 0;
    uint64_t total_checked_positions = 0;
    uint64_t total_mismatches = 0;
    uint64_t total_block_failures = 0;

    // 2. 層 from_n .. to_n の各区画を (n 昇順, A 昇順) に検査
    for (int n = opt.from_n; n <= opt.to_n; ++n) {
        for (int A = 0; A <= n; ++A) {
            int B = n - A;
            int key = block_key(A, B);

            if (opt.resume && resume_state.passed_keys.find(key) != resume_state.passed_keys.end()) {
                ++skipped_blocks;
                continue;
            }

            auto t_blk_start = std::chrono::steady_clock::now();

            uint64_t n6A = COMB.N6(A);
            uint64_t n6B = COMB.N6(B);
            uint64_t positions = n6A * n6B;
            uint64_t self_bytes = (positions + 7u) / 8u;

            auto dst_list = get_destination_blocks(A, B);

            // 自身＋全行き先区画の合計バイト数を計算し、1パスで予算内に収まるか判定
            uint64_t full_ws_bytes = self_bytes;
            bool self_is_dst = false;
            std::vector<std::pair<int, int>> external_dsts;
            for (const auto& d : dst_list) {
                if (d.first == A && d.second == B) {
                    self_is_dst = true;
                } else {
                    external_dsts.push_back(d);
                    uint64_t dpos = COMB.N6(d.first) * COMB.N6(d.second);
                    full_ws_bytes += (dpos + 7u) / 8u;
                }
            }

            uint64_t block_manifest_errs = 0;
            uint64_t block_mismatches = 0;
            std::vector<MismatchRecord> collected_mismatches;
            bool cur_loaded_ok = false;
            bool all_dsts_loaded = true;

            if (A == 0 || B == 0 || full_ws_bytes <= max_budget_bytes) {
                // ===== 1パス検査モード（自身＋全行き先がメモリ予算内に一括で収まる場合） =====
                std::vector<std::pair<int, int>> required;
                required.push_back({A, B});
                for (const auto& d : external_dsts) required.push_back(d);
                cache.prepare_blocks(required);

                auto cur_blk = cache.get(A, B);
                cur_loaded_ok = (cur_blk && cur_blk->load_ok);
                if (!cur_blk || !cur_blk->manifest_ok) {
                    if (cur_blk) {
                        for (const auto& emsg : cur_blk->errors) {
                            ++block_manifest_errs;
                            log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                    << "\ttype=BLOCK_FORMAT_OR_MANIFEST\tdetail=" << emsg << "\n";
                        }
                    } else {
                        ++block_manifest_errs;
                        log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                << "\ttype=INTERNAL\tdetail=Cache miss after prepare\n";
                    }
                }

                for (const auto& d : external_dsts) {
                    auto dblk = cache.get(d.first, d.second);
                    if (!dblk || !dblk->load_ok) {
                        all_dsts_loaded = false;
                        ++block_manifest_errs;
                        log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                << "\ttype=DEST_LOAD_FAIL\tdst=(" << d.first << "," << d.second << ")"
                                << "\tdetail=" << (dblk && !dblk->errors.empty() ? dblk->errors[0] : "missing")
                                << "\n";
                    } else if (!dblk->manifest_ok) {
                        ++block_manifest_errs;
                        log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                << "\ttype=DEST_MANIFEST_FAIL\tdst=(" << d.first << "," << d.second << ")"
                                << "\tdetail=" << (!dblk->errors.empty() ? dblk->errors[0] : "invalid")
                                << "\n";
                    }
                }

                if (cur_loaded_ok && all_dsts_loaded) {
                    const uint8_t* src_bits = cur_blk->data.data();

                    if (A == 0) {
                        auto tuples_B = generate_tuples6(B);
                        Tuple6 zero_a{0, 0, 0, 0, 0, 0};
                        for (uint64_t rb = 0; rb < n6B; ++rb) {
                            uint8_t rec = get_bit(src_bits, rb);
                            if (rec != 1) {
                                ++block_mismatches;
                                if (static_cast<int>(collected_mismatches.size()) < opt.max_errors_per_block) {
                                    collected_mismatches.push_back(
                                        MismatchRecord{rb, zero_a, tuples_B[static_cast<size_t>(rb)], rec, 1});
                                }
                            }
                        }
                    } else if (B == 0) {
                        auto tuples_A = generate_tuples6(A);
                        Tuple6 zero_b{0, 0, 0, 0, 0, 0};
                        for (uint64_t ra = 0; ra < n6A; ++ra) {
                            uint8_t rec = get_bit(src_bits, ra);
                            if (rec != 0) {
                                ++block_mismatches;
                                if (static_cast<int>(collected_mismatches.size()) < opt.max_errors_per_block) {
                                    collected_mismatches.push_back(
                                        MismatchRecord{ra, tuples_A[static_cast<size_t>(ra)], zero_b, rec, 0});
                                }
                            }
                        }
                    } else {
                        auto tuples_A = generate_tuples6(A);
                        auto tuples_B = generate_tuples6(B);

                        const uint8_t* dst_ptr_table[MAX_STONES_SUPPORTED + 1][MAX_STONES_SUPPORTED + 1]{};
                        for (const auto& d : dst_list) {
                            dst_ptr_table[d.first][d.second] = cache.get(d.first, d.second)->data.data();
                        }

                        int workers = static_cast<int>(std::min<uint64_t>(opt.threads, std::max<uint64_t>(1, n6A)));
                        std::atomic<uint64_t> next_ra{0};
                        constexpr uint64_t ROW_CHUNK = 64;

                        std::vector<uint64_t> thread_mismatches(static_cast<size_t>(workers), 0);
                        std::vector<std::vector<MismatchRecord>> thread_records(static_cast<size_t>(workers));

                        auto worker_fn = [&](int tid) {
                            uint64_t local_mismatches = 0;
                            auto& local_recs = thread_records[static_cast<size_t>(tid)];
                            Tuple6 zero_b{0, 0, 0, 0, 0, 0};

                            while (true) {
                                uint64_t ra_begin = next_ra.fetch_add(ROW_CHUNK, std::memory_order_relaxed);
                                if (ra_begin >= n6A) break;
                                uint64_t ra_end = std::min<uint64_t>(n6A, ra_begin + ROW_CHUNK);

                                for (uint64_t ra = ra_begin; ra < ra_end; ++ra) {
                                    const Tuple6& a = tuples_A[static_cast<size_t>(ra)];

                                    PrecompRowMove moves[6];
                                    int num_moves = 0;
                                    for (int hole = 0; hole < 6; ++hole) {
                                        if (a[hole] == 0) continue;
                                        MoveResult mr0 = apply_move_spec(a, zero_b, hole);
                                        PrecompRowMove pm{};
                                        pm.same_turn = mr0.same_turn;
                                        if (mr0.same_turn) {
                                            int Ap = mr0.next_A;
                                            int added_b = mr0.next_B;
                                            int Bp = B + added_b;
                                            pm.dst_bits = dst_ptr_table[Ap][Bp];
                                            pm.ra_ap = rank6_fast(mr0.next_a, Ap);
                                            pm.N6_Ap = COMB.N6(Ap);
                                            pm.N6_Bp = COMB.N6(Bp);
                                            pm.ra_ap_mul_N6Bp = pm.ra_ap * pm.N6_Bp;
                                            pm.delta_b = mr0.next_b;
                                            pm.Bp = Bp;
                                            pm.added_b = added_b;
                                            pm.win_target_bit = 1;
                                        } else {
                                            int added_b = mr0.next_A;
                                            int Ap = mr0.next_B;
                                            int Bp = B + added_b;
                                            pm.dst_bits = dst_ptr_table[Bp][Ap];
                                            pm.ra_ap = rank6_fast(mr0.next_b, Ap);
                                            pm.N6_Ap = COMB.N6(Ap);
                                            pm.N6_Bp = COMB.N6(Bp);
                                            pm.ra_ap_mul_N6Bp = 0;
                                            pm.delta_b = mr0.next_a;
                                            pm.Bp = Bp;
                                            pm.added_b = added_b;
                                            pm.win_target_bit = 0;
                                        }
                                        moves[num_moves++] = pm;
                                    }

                                    std::stable_sort(moves, moves + num_moves,
                                                     [](const PrecompRowMove& x, const PrecompRowMove& y) {
                                                         int score_x = (x.added_b == 0 ? 2 : 0) + (x.same_turn ? 1 : 0);
                                                         int score_y = (y.added_b == 0 ? 2 : 0) + (y.same_turn ? 1 : 0);
                                                         return score_x > score_y;
                                                     });

                                    uint64_t row_base = ra * n6B;
                                    for (uint64_t rb = 0; rb < n6B; ++rb) {
                                        uint64_t idx = row_base + rb;
                                        uint8_t recorded = get_bit(src_bits, idx);
                                        uint8_t expected = 0;
                                        const Tuple6& b = tuples_B[static_cast<size_t>(rb)];

                                        for (int m = 0; m < num_moves; ++m) {
                                            const auto& mv = moves[m];
                                            uint64_t rb_bp;
                                            if (mv.added_b == 0) {
                                                rb_bp = rb;
                                            } else {
                                                Tuple6 bp{
                                                    static_cast<uint8_t>(b[0] + mv.delta_b[0]),
                                                    static_cast<uint8_t>(b[1] + mv.delta_b[1]),
                                                    static_cast<uint8_t>(b[2] + mv.delta_b[2]),
                                                    static_cast<uint8_t>(b[3] + mv.delta_b[3]),
                                                    static_cast<uint8_t>(b[4] + mv.delta_b[4]),
                                                    static_cast<uint8_t>(b[5] + mv.delta_b[5])
                                                };
                                                rb_bp = rank6_fast(bp, mv.Bp);
                                            }
                                            uint64_t dst_idx = mv.same_turn
                                                                   ? (mv.ra_ap_mul_N6Bp + rb_bp)
                                                                   : (rb_bp * mv.N6_Ap + mv.ra_ap);
                                            if (get_bit(mv.dst_bits, dst_idx) == mv.win_target_bit) {
                                                expected = 1;
                                                break;
                                            }
                                        }

                                        if (recorded != expected) {
                                            ++local_mismatches;
                                            if (static_cast<int>(local_recs.size()) < opt.max_errors_per_block) {
                                                local_recs.push_back(MismatchRecord{idx, a, b, recorded, expected});
                                            }
                                        }
                                    }
                                }
                            }

                            thread_mismatches[static_cast<size_t>(tid)] = local_mismatches;
                        };

                        if (workers <= 1) {
                            worker_fn(0);
                        } else {
                            std::vector<std::thread> pool;
                            pool.reserve(static_cast<size_t>(workers));
                            for (int w = 0; w < workers; ++w) {
                                pool.emplace_back(worker_fn, w);
                            }
                            for (auto& th : pool) th.join();
                        }

                        for (int w = 0; w < workers; ++w) {
                            block_mismatches += thread_mismatches[static_cast<size_t>(w)];
                            for (const auto& r : thread_records[static_cast<size_t>(w)]) {
                                collected_mismatches.push_back(r);
                            }
                        }
                    }
                }
            } else {
                // ===== マルチパス検査モード（行き先区画群の合計がメモリ予算を超える大きな区画用） =====
                // expected_bits (self_bytes) を確保し、残りのキャッシュ予算内に収まるバッチごとに
                // 行き先区画を入れ替えながら expected を蓄積することで、メモリ上限を厳密に守る。
                uint64_t batch_cache_budget = (max_budget_bytes > self_bytes)
                                                  ? (max_budget_bytes - self_bytes)
                                                  : self_bytes;

                // すでにキャッシュにある行き先区画を優先して先頭に並べ、再ロードを最小化する
                std::vector<std::pair<int, int>> ordered_dsts;
                for (const auto& d : external_dsts) {
                    if (cache.contains(d.first, d.second)) ordered_dsts.push_back(d);
                }
                for (const auto& d : external_dsts) {
                    if (!cache.contains(d.first, d.second)) ordered_dsts.push_back(d);
                }

                std::vector<std::vector<std::pair<int, int>>> batches;
                size_t idx_d = 0;
                while (idx_d < ordered_dsts.size()) {
                    std::vector<std::pair<int, int>> batch;
                    uint64_t used = self_bytes;
                    while (idx_d < ordered_dsts.size()) {
                        uint64_t dpos = COMB.N6(ordered_dsts[idx_d].first) * COMB.N6(ordered_dsts[idx_d].second);
                        uint64_t dbytes = (dpos + 7u) / 8u;
                        if (!batch.empty() && used + dbytes > batch_cache_budget) {
                            break;
                        }
                        batch.push_back(ordered_dsts[idx_d]);
                        used += dbytes;
                        ++idx_d;
                    }
                    batches.push_back(std::move(batch));
                }
                if (batches.empty()) {
                    batches.emplace_back();
                }

                std::vector<uint8_t> expected_bits(static_cast<size_t>(self_bytes), 0);
                auto tuples_A = generate_tuples6(A);
                auto tuples_B = generate_tuples6(B);
                bool checked_self_manifest = false;

                for (size_t b_i = 0; b_i < batches.size(); ++b_i) {
                    std::vector<std::pair<int, int>> req;
                    req.push_back({A, B});
                    for (const auto& d : batches[b_i]) req.push_back(d);
                    cache.prepare_blocks(req, batch_cache_budget);

                    auto cur_blk = cache.get(A, B);
                    if (!checked_self_manifest) {
                        checked_self_manifest = true;
                        cur_loaded_ok = (cur_blk && cur_blk->load_ok);
                        if (!cur_blk || !cur_blk->manifest_ok) {
                            if (cur_blk) {
                                for (const auto& emsg : cur_blk->errors) {
                                    ++block_manifest_errs;
                                    log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                            << "\ttype=BLOCK_FORMAT_OR_MANIFEST\tdetail=" << emsg << "\n";
                                }
                            } else {
                                ++block_manifest_errs;
                                log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                        << "\ttype=INTERNAL\tdetail=Cache miss after prepare\n";
                            }
                        }
                    }

                    bool batch_dsts_ok = true;
                    for (const auto& d : batches[b_i]) {
                        auto dblk = cache.get(d.first, d.second);
                        if (!dblk || !dblk->load_ok) {
                            batch_dsts_ok = false;
                            all_dsts_loaded = false;
                            ++block_manifest_errs;
                            log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                    << "\ttype=DEST_LOAD_FAIL\tdst=(" << d.first << "," << d.second << ")"
                                    << "\tdetail=" << (dblk && !dblk->errors.empty() ? dblk->errors[0] : "missing")
                                    << "\n";
                        } else if (!dblk->manifest_ok) {
                            ++block_manifest_errs;
                            log_ofs << "ERROR\tn=" << n << "\tA=" << A << "\tB=" << B
                                    << "\ttype=DEST_MANIFEST_FAIL\tdst=(" << d.first << "," << d.second << ")"
                                    << "\tdetail=" << (!dblk->errors.empty() ? dblk->errors[0] : "invalid")
                                    << "\n";
                        }
                    }

                    if (!cur_loaded_ok || !batch_dsts_ok) continue;

                    const uint8_t* dst_ptr_table[MAX_STONES_SUPPORTED + 1][MAX_STONES_SUPPORTED + 1]{};
                    if (b_i == 0 && self_is_dst) {
                        dst_ptr_table[A][B] = cur_blk->data.data();
                    }
                    for (const auto& d : batches[b_i]) {
                        dst_ptr_table[d.first][d.second] = cache.get(d.first, d.second)->data.data();
                    }

                    // ROW_CHUNK = 64 (8の倍数) のため、各チャンクの開始ビット番号 (ra_begin * n6B) は
                    // 常に 8 の倍数となり、異なるスレッドが expected_bits の同一バイトに触れることはない。
                    int workers = static_cast<int>(std::min<uint64_t>(opt.threads, std::max<uint64_t>(1, (n6A + 63) / 64)));
                    std::atomic<uint64_t> next_ra{0};
                    constexpr uint64_t ROW_CHUNK = 64;

                    auto batch_worker = [&]() {
                        Tuple6 zero_b{0, 0, 0, 0, 0, 0};
                        while (true) {
                            uint64_t ra_begin = next_ra.fetch_add(ROW_CHUNK, std::memory_order_relaxed);
                            if (ra_begin >= n6A) break;
                            uint64_t ra_end = std::min<uint64_t>(n6A, ra_begin + ROW_CHUNK);

                            for (uint64_t ra = ra_begin; ra < ra_end; ++ra) {
                                const Tuple6& a = tuples_A[static_cast<size_t>(ra)];

                                PrecompRowMove moves[6];
                                int num_moves = 0;
                                for (int hole = 0; hole < 6; ++hole) {
                                    if (a[hole] == 0) continue;
                                    MoveResult mr0 = apply_move_spec(a, zero_b, hole);
                                    PrecompRowMove pm{};
                                    pm.same_turn = mr0.same_turn;
                                    if (mr0.same_turn) {
                                        int Ap = mr0.next_A;
                                        int added_b = mr0.next_B;
                                        int Bp = B + added_b;
                                        pm.dst_bits = dst_ptr_table[Ap][Bp];
                                        if (!pm.dst_bits) continue;
                                        pm.ra_ap = rank6_fast(mr0.next_a, Ap);
                                        pm.N6_Ap = COMB.N6(Ap);
                                        pm.N6_Bp = COMB.N6(Bp);
                                        pm.ra_ap_mul_N6Bp = pm.ra_ap * pm.N6_Bp;
                                        pm.delta_b = mr0.next_b;
                                        pm.Bp = Bp;
                                        pm.added_b = added_b;
                                        pm.win_target_bit = 1;
                                    } else {
                                        int added_b = mr0.next_A;
                                        int Ap = mr0.next_B;
                                        int Bp = B + added_b;
                                        pm.dst_bits = dst_ptr_table[Bp][Ap];
                                        if (!pm.dst_bits) continue;
                                        pm.ra_ap = rank6_fast(mr0.next_b, Ap);
                                        pm.N6_Ap = COMB.N6(Ap);
                                        pm.N6_Bp = COMB.N6(Bp);
                                        pm.ra_ap_mul_N6Bp = 0;
                                        pm.delta_b = mr0.next_a;
                                        pm.Bp = Bp;
                                        pm.added_b = added_b;
                                        pm.win_target_bit = 0;
                                    }
                                    moves[num_moves++] = pm;
                                }
                                if (num_moves == 0) continue;

                                uint64_t row_base = ra * n6B;
                                for (uint64_t rb = 0; rb < n6B; ++rb) {
                                    uint64_t idx = row_base + rb;
                                    if (get_bit(expected_bits.data(), idx) == 1) continue;
                                    const Tuple6& b = tuples_B[static_cast<size_t>(rb)];

                                    for (int m = 0; m < num_moves; ++m) {
                                        const auto& mv = moves[m];
                                        uint64_t rb_bp;
                                        if (mv.added_b == 0) {
                                            rb_bp = rb;
                                        } else {
                                            Tuple6 bp{
                                                static_cast<uint8_t>(b[0] + mv.delta_b[0]),
                                                static_cast<uint8_t>(b[1] + mv.delta_b[1]),
                                                static_cast<uint8_t>(b[2] + mv.delta_b[2]),
                                                static_cast<uint8_t>(b[3] + mv.delta_b[3]),
                                                static_cast<uint8_t>(b[4] + mv.delta_b[4]),
                                                static_cast<uint8_t>(b[5] + mv.delta_b[5])
                                            };
                                            rb_bp = rank6_fast(bp, mv.Bp);
                                        }
                                        uint64_t dst_idx = mv.same_turn
                                                               ? (mv.ra_ap_mul_N6Bp + rb_bp)
                                                               : (rb_bp * mv.N6_Ap + mv.ra_ap);
                                        if (get_bit(mv.dst_bits, dst_idx) == mv.win_target_bit) {
                                            set_bit_1(expected_bits.data(), idx);
                                            break;
                                        }
                                    }
                                }
                            }
                        }
                    };

                    if (workers <= 1) {
                        batch_worker();
                    } else {
                        std::vector<std::thread> pool;
                        pool.reserve(static_cast<size_t>(workers));
                        for (int w = 0; w < workers; ++w) pool.emplace_back(batch_worker);
                        for (auto& th : pool) th.join();
                    }
                }

                // 全バッチ終了後、記録値 src_bits と蓄積した expected_bits を比較
                auto cur_blk = cache.get(A, B);
                if (cur_loaded_ok && all_dsts_loaded && cur_blk) {
                    const uint8_t* src_bits = cur_blk->data.data();
                    int workers = static_cast<int>(std::min<uint64_t>(opt.threads, std::max<uint64_t>(1, n6A)));
                    std::atomic<uint64_t> next_ra{0};
                    constexpr uint64_t ROW_CHUNK = 64;

                    std::vector<uint64_t> thread_mismatches(static_cast<size_t>(workers), 0);
                    std::vector<std::vector<MismatchRecord>> thread_records(static_cast<size_t>(workers));

                    auto cmp_worker = [&](int tid) {
                        uint64_t local_mismatches = 0;
                        auto& local_recs = thread_records[static_cast<size_t>(tid)];
                        while (true) {
                            uint64_t ra_begin = next_ra.fetch_add(ROW_CHUNK, std::memory_order_relaxed);
                            if (ra_begin >= n6A) break;
                            uint64_t ra_end = std::min<uint64_t>(n6A, ra_begin + ROW_CHUNK);
                            for (uint64_t ra = ra_begin; ra < ra_end; ++ra) {
                                uint64_t row_base = ra * n6B;
                                for (uint64_t rb = 0; rb < n6B; ++rb) {
                                    uint64_t idx = row_base + rb;
                                    uint8_t rec = get_bit(src_bits, idx);
                                    uint8_t exp = get_bit(expected_bits.data(), idx);
                                    if (rec != exp) {
                                        ++local_mismatches;
                                        if (static_cast<int>(local_recs.size()) < opt.max_errors_per_block) {
                                            local_recs.push_back(MismatchRecord{
                                                idx,
                                                tuples_A[static_cast<size_t>(ra)],
                                                tuples_B[static_cast<size_t>(rb)],
                                                rec,
                                                exp});
                                        }
                                    }
                                }
                            }
                        }
                        thread_mismatches[static_cast<size_t>(tid)] = local_mismatches;
                    };

                    if (workers <= 1) {
                        cmp_worker(0);
                    } else {
                        std::vector<std::thread> pool;
                        pool.reserve(static_cast<size_t>(workers));
                        for (int w = 0; w < workers; ++w) pool.emplace_back(cmp_worker, w);
                        for (auto& th : pool) th.join();
                    }

                    for (int w = 0; w < workers; ++w) {
                        block_mismatches += thread_mismatches[static_cast<size_t>(w)];
                        for (const auto& r : thread_records[static_cast<size_t>(w)]) {
                            collected_mismatches.push_back(r);
                        }
                    }
                }
            }

            std::sort(collected_mismatches.begin(), collected_mismatches.end(),
                      [](const MismatchRecord& x, const MismatchRecord& y) {
                          return x.idx < y.idx;
                      });
            if (static_cast<int>(collected_mismatches.size()) > opt.max_errors_per_block) {
                collected_mismatches.resize(static_cast<size_t>(opt.max_errors_per_block));
            }

            for (const auto& mr : collected_mismatches) {
                log_ofs << "MISMATCH\tn=" << n << "\tA=" << A << "\tB=" << B
                        << "\tindex=" << mr.idx
                        << "\tpos=" << format_pos12(mr.a, mr.b)
                        << "\trecorded=" << int(mr.recorded)
                        << "\texpected=" << int(mr.expected) << "\n";
            }

            auto t_blk_end = std::chrono::steady_clock::now();
            double blk_sec = std::chrono::duration<double>(t_blk_end - t_blk_start).count();

            bool block_pass = (block_manifest_errs == 0) &&
                              (block_mismatches == 0) &&
                              cur_loaded_ok &&
                              all_dsts_loaded;

            log_ofs << "BLOCK\tn=" << n
                    << "\tA=" << A
                    << "\tB=" << B
                    << "\tpositions=" << positions
                    << "\tmismatches=" << block_mismatches
                    << "\tmanifest_errors=" << block_manifest_errs
                    << "\tsec=" << std::fixed << std::setprecision(6) << blk_sec
                    << "\tstatus=" << (block_pass ? "PASS" : "FAIL") << "\n";
            log_ofs.flush();

            ++checked_blocks;
            total_checked_positions += positions;
            total_mismatches += block_mismatches;
            global_manifest_errors += block_manifest_errs;
            if (!block_pass) {
                ++total_block_failures;
            }
        }
    }

    auto t_global_end = std::chrono::steady_clock::now();
    double total_sec = std::chrono::duration<double>(t_global_end - t_global_start).count();

    bool overall_pass = (global_manifest_errors == 0) &&
                        (total_mismatches == 0) &&
                        (total_block_failures == 0);

    std::ostringstream summary;
    summary << "SUMMARY\tfrom_n=" << opt.from_n
            << "\tto_n=" << opt.to_n
            << "\tchecked_blocks=" << checked_blocks
            << "\tskipped_blocks=" << skipped_blocks
            << "\tchecked_positions=" << total_checked_positions
            << "\tresumed_positions=" << resume_state.resumed_positions
            << "\tmismatches=" << total_mismatches
            << "\tmanifest_errors=" << global_manifest_errors
            << "\tfailed_blocks=" << total_block_failures
            << "\tsec=" << std::fixed << std::setprecision(3) << total_sec
            << "\tRESULT=" << (overall_pass ? "PASS" : "FAIL") << "\n";

    std::cout << summary.str();
    log_ofs << summary.str();
    log_ofs.flush();

    return overall_pass ? 0 : 1;
}

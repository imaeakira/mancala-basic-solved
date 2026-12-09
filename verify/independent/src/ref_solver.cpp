#include "mancala_common.hpp"

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

using namespace mancala;

namespace {

struct Options {
    int max_n = -1;
    std::string out_dir;
    int threads = 1;
    bool compress = false;
    std::string timing_tsv;
};

void print_usage(const char* prog) {
    std::cerr << "Usage: " << prog
              << " --max-n <N> --out <dir> [--threads <T>] [--compress] [--timing-tsv <file>]\n";
}

bool parse_args(int argc, char** argv, Options& opt) {
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if ((a == "--max-n" || a == "-n") && i + 1 < argc) {
            opt.max_n = std::atoi(argv[++i]);
        } else if ((a == "--out" || a == "-o") && i + 1 < argc) {
            opt.out_dir = argv[++i];
        } else if ((a == "--threads" || a == "-t") && i + 1 < argc) {
            opt.threads = std::atoi(argv[++i]);
        } else if (a == "--compress" || a == "-z") {
            opt.compress = true;
        } else if (a == "--timing-tsv" && i + 1 < argc) {
            opt.timing_tsv = argv[++i];
        } else {
            return false;
        }
    }
    if (opt.max_n < 0 || opt.max_n > MAX_STONES_SUPPORTED) return false;
    if (opt.out_dir.empty()) return false;
    if (opt.threads < 1) opt.threads = 1;
    return true;
}

} // namespace

int main(int argc, char** argv) {
    Options opt;
    if (!parse_args(argc, argv, opt)) {
        print_usage(argv[0]);
        return 1;
    }

    auto t_global_start = std::chrono::steady_clock::now();

    std::filesystem::path out_dir(opt.out_dir);
    std::error_code ec;
    std::filesystem::create_directories(out_dir, ec);
    if (ec) {
        std::cerr << "Error: cannot create output directory: " << opt.out_dir << "\n";
        return 1;
    }

    std::ofstream timing_ofs;
    if (!opt.timing_tsv.empty()) {
        std::filesystem::path tp(opt.timing_tsv);
        if (tp.has_parent_path()) {
            std::filesystem::create_directories(tp.parent_path(), ec);
        }
        timing_ofs.open(tp, std::ios::binary | std::ios::trunc);
        if (!timing_ofs) {
            std::cerr << "Error: cannot open timing file: " << opt.timing_tsv << "\n";
            return 1;
        }
        timing_ofs << "n\tA\tB\tpositions\twins\tbytes\tsec\n";
        timing_ofs.flush();
    }

    // m = 0..max_n の6つ組を辞書順（順位 0..N6(m)-1 の順）に用意
    std::vector<std::vector<Tuple6>> tuples(opt.max_n + 1);
    for (int m = 0; m <= opt.max_n; ++m) {
        tuples[m] = generate_tuples6(m);
    }

    // 確定済みの区画ビット列 solved[A][B]
    std::vector<std::vector<std::vector<uint8_t>>> solved(
        opt.max_n + 1, std::vector<std::vector<uint8_t>>(opt.max_n + 1));

    std::vector<ManifestEntry> manifest_entries;
    uint64_t grand_total_positions = 0;
    uint64_t grand_total_wins = 0;

    // 層の昇順 n = 0 .. max_n に確定させる
    for (int n = 0; n <= opt.max_n; ++n) {
        std::vector<double> block_sec(n + 1, 0.0);

        // 1. 基底区画 A = 0, B = n: すべて 1（手番の人の勝ち）
        {
            auto t0 = std::chrono::steady_clock::now();
            int A = 0;
            int B = n;
            uint64_t positions = COMB.N6(A) * COMB.N6(B);
            uint64_t bytes = (positions + 7u) / 8u;
            std::vector<uint8_t> bits(static_cast<size_t>(bytes), 0);
            for (uint64_t idx = 0; idx < positions; ++idx) {
                set_bit_1(bits.data(), idx);
            }
            solved[A][B] = std::move(bits);
            auto t1 = std::chrono::steady_clock::now();
            block_sec[A] = std::chrono::duration<double>(t1 - t0).count();
        }

        // 2. 基底区画 A = n (>= 1), B = 0: すべて 0（手番の人の負け）
        if (n >= 1) {
            auto t0 = std::chrono::steady_clock::now();
            int A = n;
            int B = 0;
            uint64_t positions = COMB.N6(A) * COMB.N6(B);
            uint64_t bytes = (positions + 7u) / 8u;
            solved[A][B].assign(static_cast<size_t>(bytes), 0);
            auto t1 = std::chrono::steady_clock::now();
            block_sec[A] = std::chrono::duration<double>(t1 - t0).count();
        }

        // 3. 一般区画 1 <= A <= B (A + B = n)
        // 同一層内の遷移（ゴールを通らない着手）は (A, B) <-> (B, A) の間でのみ起こるため、
        // ペア {(A, B), (B, A)} ごとに独立にメモ化再帰で確定できる。
        std::vector<int> pair_As;
        for (int A = 1; A <= n - A; ++A) {
            pair_As.push_back(A);
        }

        std::atomic<size_t> next_pair_idx{0};
        int num_workers = std::min<int>(opt.threads, static_cast<int>(pair_As.size()));

        auto solve_pair = [&](int A) {
            int B = n - A;
            auto t0 = std::chrono::steady_clock::now();

            uint64_t n6A = COMB.N6(A);
            uint64_t n6B = COMB.N6(B);
            uint64_t positions = n6A * n6B;
            uint64_t bytes = (positions + 7u) / 8u;

            // メモの状態: 0 = 負け, 1 = 勝ち, 2 = 未計算, 3 = 計算中（閉路検査用）
            constexpr uint8_t UNVISITED = 2;
            constexpr uint8_t IN_PROGRESS = 3;

            std::vector<uint8_t> memo_AB(static_cast<size_t>(positions), UNVISITED);
            std::vector<uint8_t> memo_BA;
            if (A != B) {
                memo_BA.assign(static_cast<size_t>(positions), UNVISITED);
            }

            // ルールどおりの素直なメモ化再帰
            auto eval = [&](auto& self, const Tuple6& a, int curA, const Tuple6& b, int curB) -> uint8_t {
                if (curA == 0) return 1; // 自陣が空: 手番の人の勝ち
                if (curB == 0) return 0; // 相手陣が空: 手番の人の負け

                uint64_t idx = block_index_spec(a, curA, b, curB);
                if (curA + curB < n) {
                    return get_bit(solved[curA][curB].data(), idx);
                }

                // curA + curB == n: (A, B) または (B, A)
                uint8_t& cell = (curA == A) ? memo_AB[static_cast<size_t>(idx)]
                                            : memo_BA[static_cast<size_t>(idx)];
                if (cell == 0 || cell == 1) {
                    return cell;
                }
                if (cell == IN_PROGRESS) {
                    std::cerr << "FATAL: cycle detected at " << format_pos12(a, b) << "\n";
                    std::abort();
                }
                cell = IN_PROGRESS;

                uint8_t win = 0;
                for (int hole = 0; hole < 6; ++hole) {
                    if (a[hole] == 0) continue;
                    MoveResult mr = apply_move_spec(a, b, hole);
                    uint8_t child_val = self(self, mr.next_a, mr.next_A, mr.next_b, mr.next_B);
                    bool winning_move = mr.same_turn ? (child_val == 1) : (child_val == 0);
                    if (winning_move) {
                        win = 1;
                        break;
                    }
                }

                cell = win;
                return win;
            };

            std::vector<uint8_t> bits_AB(static_cast<size_t>(bytes), 0);
            for (uint64_t ra = 0; ra < n6A; ++ra) {
                const Tuple6& a = tuples[A][static_cast<size_t>(ra)];
                for (uint64_t rb = 0; rb < n6B; ++rb) {
                    const Tuple6& b = tuples[B][static_cast<size_t>(rb)];
                    uint8_t v = eval(eval, a, A, b, B);
                    if (v == 1) {
                        set_bit_1(bits_AB.data(), ra * n6B + rb);
                    }
                }
            }
            auto t_mid = std::chrono::steady_clock::now();

            if (A == B) {
                solved[A][B] = std::move(bits_AB);
                block_sec[A] = std::chrono::duration<double>(t_mid - t0).count();
            } else {
                std::vector<uint8_t> bits_BA(static_cast<size_t>(bytes), 0);
                for (uint64_t rb = 0; rb < n6B; ++rb) {
                    const Tuple6& b = tuples[B][static_cast<size_t>(rb)];
                    for (uint64_t ra = 0; ra < n6A; ++ra) {
                        const Tuple6& a = tuples[A][static_cast<size_t>(ra)];
                        uint8_t v = eval(eval, b, B, a, A);
                        if (v == 1) {
                            set_bit_1(bits_BA.data(), rb * n6A + ra);
                        }
                    }
                }
                auto t1 = std::chrono::steady_clock::now();
                double total_pair_sec = std::chrono::duration<double>(t1 - t0).count();
                solved[A][B] = std::move(bits_AB);
                solved[B][A] = std::move(bits_BA);
                block_sec[A] = total_pair_sec * 0.5;
                block_sec[B] = total_pair_sec * 0.5;
            }
        };

        if (num_workers <= 1) {
            for (int A : pair_As) {
                solve_pair(A);
            }
        } else {
            std::vector<std::thread> pool;
            pool.reserve(static_cast<size_t>(num_workers));
            for (int w = 0; w < num_workers; ++w) {
                pool.emplace_back([&]() {
                    while (true) {
                        size_t idx = next_pair_idx.fetch_add(1);
                        if (idx >= pair_As.size()) break;
                        solve_pair(pair_As[idx]);
                    }
                });
            }
            for (auto& th : pool) th.join();
        }

        // 4. 層 n の全区画を A = 0 .. n の昇順でファイル出力＆目録登録
        for (int A = 0; A <= n; ++A) {
            int B = n - A;
            const auto& bits = solved[A][B];
            uint64_t positions = COMB.N6(A) * COMB.N6(B);
            uint64_t bytes = (positions + 7u) / 8u;
            uint64_t wins = count_wins(bits.data(), positions);
            std::string sha = sha256_hex(bits.data(), bits.size());

            std::filesystem::path fpath = out_dir / block_rel_path(n, A, B, opt.compress);
            std::string err;
            bool ok = opt.compress
                          ? write_zlib_file(fpath, bits.data(), bits.size(), err)
                          : write_raw_file(fpath, bits.data(), bits.size(), err);
            if (!ok) {
                std::cerr << "Error writing block (" << A << "," << B << "): " << err << "\n";
                return 1;
            }

            ManifestEntry me;
            me.n = n;
            me.A = A;
            me.B = B;
            me.positions = positions;
            me.wins = wins;
            me.bytes = bytes;
            me.sha256 = sha;
            manifest_entries.push_back(me);

            grand_total_positions += positions;
            grand_total_wins += wins;

            if (timing_ofs) {
                timing_ofs << n << '\t'
                           << A << '\t'
                           << B << '\t'
                           << positions << '\t'
                           << wins << '\t'
                           << bytes << '\t'
                           << std::fixed << std::setprecision(6) << block_sec[A] << '\n';
                timing_ofs.flush();
            }
        }
    }

    std::string merr;
    if (!write_manifest(out_dir / "manifest.tsv", manifest_entries, merr)) {
        std::cerr << "Error writing manifest.tsv: " << merr << "\n";
        return 1;
    }

    auto t_global_end = std::chrono::steady_clock::now();
    double total_sec = std::chrono::duration<double>(t_global_end - t_global_start).count();

    std::cout << "ref_solver finished: max_n=" << opt.max_n
              << ", blocks=" << manifest_entries.size()
              << ", positions=" << grand_total_positions
              << ", wins=" << grand_total_wins
              << ", sec=" << std::fixed << std::setprecision(3) << total_sec << "\n";
    return 0;
}

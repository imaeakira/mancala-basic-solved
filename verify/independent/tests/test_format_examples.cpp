#include "../src/mancala_common.hpp"

#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

using namespace mancala;

namespace {

struct TestLogger {
    std::ofstream ofs;
    int passed = 0;
    int failed = 0;

    explicit TestLogger(const std::string& path) {
        if (!path.empty()) {
            std::filesystem::path p(path);
            if (p.has_parent_path()) {
                std::error_code ec;
                std::filesystem::create_directories(p.parent_path(), ec);
            }
            ofs.open(p, std::ios::binary | std::ios::app);
        }
    }

    void check(bool cond, const std::string& name, const std::string& detail = "") {
        if (cond) {
            ++passed;
            std::string msg = "[PASS] " + name;
            if (!detail.empty()) msg += " (" + detail + ")";
            std::cout << msg << "\n";
            if (ofs) {
                ofs << msg << "\n";
                ofs.flush();
            }
        } else {
            ++failed;
            std::string msg = "[FAIL] " + name;
            if (!detail.empty()) msg += " (" + detail + ")";
            std::cerr << msg << "\n";
            if (ofs) {
                ofs << msg << "\n";
                ofs.flush();
            }
        }
    }
};

} // namespace

int main(int argc, char** argv) {
    std::string out_path;
    for (int i = 1; i + 1 < argc; ++i) {
        if (std::string(argv[i]) == "--out") {
            out_path = argv[i + 1];
            ++i;
        }
    }

    TestLogger log(out_path);

    // 1. docs/format.md の順位 r_m(x) の表 (全8例)
    struct RankCase {
        Tuple6 x;
        int m;
        uint64_t expected;
        const char* label;
    };
    const RankCase rank_cases[] = {
        {{0, 0, 0, 0, 0, 0},  0, 0,      "r_0(0,0,0,0,0,0) == 0"},
        {{0, 0, 0, 0, 0, 1},  1, 0,      "r_1(0,0,0,0,0,1) == 0"},
        {{0, 0, 0, 0, 1, 0},  1, 1,      "r_1(0,0,0,0,1,0) == 1"},
        {{1, 0, 0, 0, 0, 0},  1, 5,      "r_1(1,0,0,0,0,0) == 5"},
        {{0, 0, 0, 0, 0, 24}, 24, 0,     "r_24(0,0,0,0,0,24) == 0"},
        {{24, 0, 0, 0, 0, 0}, 24, 118754,"r_24(24,0,0,0,0,0) == 118754"},
        {{4, 4, 4, 4, 4, 4},  24, 71970, "r_24(4,4,4,4,4,4) == 71970"},
        {{1, 2, 3, 4, 5, 6},  21, 16538, "r_21(1,2,3,4,5,6) == 16538"},
    };
    for (const auto& tc : rank_cases) {
        uint64_t got_spec = rank6_spec(tc.x, tc.m);
        uint64_t got_fast = rank6_fast(tc.x, tc.m);
        Tuple6 unranked = unrank6(tc.m, tc.expected);
        bool ok = (got_spec == tc.expected) && (got_fast == tc.expected) && (unranked == tc.x);
        log.check(ok, std::string("format.md rank: ") + tc.label,
                  "got_spec=" + std::to_string(got_spec) + ", got_fast=" + std::to_string(got_fast));
    }

    // 2. N6(24)、区画総数 1225、全局面数 C(60, 12) = 1,399,358,844,975、初期局面の番号
    log.check(COMB.N6(24) == 118755ULL, "format.md N6(24) == 118755",
              "got=" + std::to_string(COMB.N6(24)));

    uint64_t total_blocks = 0;
    uint64_t total_positions = 0;
    for (int n = 0; n <= 48; ++n) {
        for (int A = 0; A <= n; ++A) {
            int B = n - A;
            ++total_blocks;
            total_positions += COMB.N6(A) * COMB.N6(B);
        }
    }
    log.check(total_blocks == 1225ULL, "format.md total blocks (n<=48) == 1225",
              "got=" + std::to_string(total_blocks));
    log.check(total_positions == 1399358844975ULL && COMB.C[60][12] == 1399358844975ULL,
              "format.md total positions (n<=48) == 1,399,358,844,975",
              "got=" + std::to_string(total_positions));

    Tuple6 init_side{4, 4, 4, 4, 4, 4};
    uint64_t init_idx = block_index_spec(init_side, 24, init_side, 24);
    log.check(init_idx == 8546869320ULL,
              "format.md initial position index in (24,24) == 8,546,869,320",
              "got=" + std::to_string(init_idx));

    // 3. 初期局面からの6通りの着手 (①〜⑥)
    struct MoveCase {
        int hole; // 0-indexed (0..5 corresponds to ①..⑥)
        bool same_turn;
        Tuple6 exp_a;
        Tuple6 exp_b;
        int exp_A;
        int exp_B;
        uint64_t exp_idx;
    };
    const MoveCase move_cases[] = {
        {0, false, {4, 4, 4, 4, 4, 4}, {0, 5, 5, 5, 5, 4}, 24, 24, 8546809900ULL},
        {1, false, {4, 4, 4, 4, 4, 4}, {4, 0, 5, 5, 5, 5}, 24, 24, 8546864005ULL},
        {2, true,  {4, 4, 0, 5, 5, 5}, {4, 4, 4, 4, 4, 4}, 23, 24, 7223938620ULL},
        {3, false, {5, 4, 4, 4, 4, 4}, {4, 4, 4, 0, 5, 5}, 25, 22, 7727608065ULL},
        {4, false, {5, 5, 4, 4, 4, 4}, {4, 4, 4, 4, 0, 5}, 26, 21, 7400293425ULL},
        {5, false, {5, 5, 5, 4, 4, 4}, {4, 4, 4, 4, 4, 0}, 27, 20, 6925319110ULL},
    };
    for (const auto& mc : move_cases) {
        MoveResult mr = apply_move_spec(init_side, init_side, mc.hole);
        uint64_t idx = block_index_spec(mr.next_a, mr.next_A, mr.next_b, mr.next_B);
        bool ok = (mr.same_turn == mc.same_turn) &&
                  (mr.next_a == mc.exp_a) &&
                  (mr.next_b == mc.exp_b) &&
                  (mr.next_A == mc.exp_A) &&
                  (mr.next_B == mc.exp_B) &&
                  (idx == mc.exp_idx);
        log.check(ok, "format.md initial move hole " + std::to_string(mc.hole + 1),
                  "block=(" + std::to_string(mr.next_A) + "," + std::to_string(mr.next_B) +
                  "), same=" + std::to_string(mr.same_turn) + ", idx=" + std::to_string(idx));
    }

    // 4. 周回例2件 (一周する例・二周目でゴールを通る例)
    {
        // a = (0,0,13,0,0,0), b = (0,0,0,0,0,0), 穴③ (index 2)
        // 手番交代のため next_a = b' = (1,1,1,1,1,1), next_b = a' = (1,1,0,1,1,1)
        MoveResult mr = apply_move_spec(Tuple6{0, 0, 13, 0, 0, 0}, Tuple6{0, 0, 0, 0, 0, 0}, 2);
        Tuple6 exp_ap{1, 1, 0, 1, 1, 1};
        Tuple6 exp_bp{1, 1, 1, 1, 1, 1};
        bool ok = (!mr.same_turn) && (mr.next_a == exp_bp) && (mr.next_b == exp_ap) &&
                  (mr.next_A == 6) && (mr.next_B == 5);
        log.check(ok, "format.md wrap-around 13 stones from hole 3",
                  "next=" + format_pos12(mr.next_a, mr.next_b));
    }
    {
        // a = (0,0,0,0,0,20), b = (0,0,0,0,0,0), 穴⑥ (index 5)
        // 手番交代のため next_a = b' = (2,2,2,2,2,1), next_b = a' = (1,1,1,1,1,1), ゴール計3個
        MoveResult mr = apply_move_spec(Tuple6{0, 0, 0, 0, 0, 20}, Tuple6{0, 0, 0, 0, 0, 0}, 5);
        Tuple6 exp_ap{1, 1, 1, 1, 1, 1};
        Tuple6 exp_bp{2, 2, 2, 2, 2, 1};
        bool ok = (!mr.same_turn) && (mr.next_a == exp_bp) && (mr.next_b == exp_ap) &&
                  (mr.next_A == 11) && (mr.next_B == 6) && (20 - (mr.next_A + mr.next_B) == 3);
        log.check(ok, "format.md two-lap 20 stones from hole 6 (3 goals)",
                  "next=" + format_pos12(mr.next_a, mr.next_b));
    }
    {
        // 14個ちょうどで元の穴にも1個配られることの確認: a = (0,0,14,0,0,0), 穴③ (index 2)
        // a' = (1,1,1,1,1,1), b' = (1,1,1,1,1,1), 最後の1個は元の穴③ -> 連続着手なし
        MoveResult mr = apply_move_spec(Tuple6{0, 0, 14, 0, 0, 0}, Tuple6{0, 0, 0, 0, 0, 0}, 2);
        Tuple6 exp_all1{1, 1, 1, 1, 1, 1};
        bool ok = (!mr.same_turn) && (mr.next_a == exp_all1) && (mr.next_b == exp_all1);
        log.check(ok, "rules.md 14 stones distributes 1 stone back into starting hole",
                  "next=" + format_pos12(mr.next_a, mr.next_b));
    }

    // 5. m = 0..24 の全 593,775 組について generate_tuples6 / rank6_spec / rank6_fast の全件一致確認
    {
        bool all_ok = true;
        uint64_t checked = 0;
        for (int m = 0; m <= 24; ++m) {
            auto tuples = generate_tuples6(m);
            if (tuples.size() != COMB.N6(m)) {
                all_ok = false;
                break;
            }
            for (uint64_t idx = 0; idx < tuples.size(); ++idx) {
                const auto& x = tuples[idx];
                if (rank6_spec(x, m) != idx || rank6_fast(x, m) != idx) {
                    all_ok = false;
                    break;
                }
                if (m <= 14 && unrank6(m, idx) != x) {
                    all_ok = false;
                    break;
                }
                ++checked;
            }
            if (!all_ok) break;
        }
        log.check(all_ok, "Exhaustive rank6_spec == rank6_fast == lex index for m=0..24",
                  "checked_tuples=" + std::to_string(checked));
    }

    // 6. SHA-256 標準テストベクタ (FIPS 180-4)
    {
        std::string h_empty = sha256_hex(nullptr, 0);
        log.check(h_empty == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                  "SHA-256 vector empty string", h_empty);

        const char* abc = "abc";
        std::string h_abc = sha256_hex(reinterpret_cast<const uint8_t*>(abc), 3);
        log.check(h_abc == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                  "SHA-256 vector 'abc'", h_abc);

        const char* msg448 = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
        std::string h_448 = sha256_hex(reinterpret_cast<const uint8_t*>(msg448), std::strlen(msg448));
        log.check(h_448 == "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
                  "SHA-256 vector 448-bit multi-block", h_448);
    }

    // 7. zlib (.bits.z) 圧縮・解凍ラウンドトリップと異常検出
    {
        std::filesystem::path tmp_dir = std::filesystem::temp_directory_path() / "mancala_indep_unit_ztest";
        std::error_code ec;
        std::filesystem::remove_all(tmp_dir, ec);

        uint64_t positions = COMB.N6(4) * COMB.N6(4); // 126 * 126 = 15876 bits -> 1985 bytes (rem = 4 bits)
        uint64_t bytes = (positions + 7u) / 8u;
        std::vector<uint8_t> orig(static_cast<size_t>(bytes), 0);
        for (uint64_t i = 0; i < positions; ++i) {
            if ((i * 1315423911ULL) & 2ULL) {
                set_bit_1(orig.data(), i);
            }
        }
        std::string err;
        std::filesystem::path zfile = tmp_dir / block_rel_path(8, 4, 4, true);
        bool w_ok = write_zlib_file(zfile, orig.data(), orig.size(), err);

        std::vector<uint8_t> loaded;
        std::string used_path;
        bool r_ok = w_ok && read_block_file(tmp_dir, 8, 4, 4, bytes, loaded, used_path, err);
        bool match = r_ok && (loaded == orig) && check_unused_bits_zero(loaded.data(), positions, loaded.size());
        log.check(match, "zlib (.bits.z) round-trip and unused tail bits zero",
                  err.empty() ? "bytes=" + std::to_string(bytes) : err);

        // 末尾に余分な1バイトを足した壊れた .bits.z が拒否されること
        {
            std::ofstream bad(zfile, std::ios::binary | std::ios::app);
            char extra = 0x42;
            bad.write(&extra, 1);
        }
        std::vector<uint8_t> loaded_bad;
        bool bad_rejected = !read_block_file(tmp_dir, 8, 4, 4, bytes, loaded_bad, used_path, err);
        log.check(bad_rejected, "zlib rejects trailing garbage bytes", err);

        std::filesystem::remove_all(tmp_dir, ec);
    }

    // 8. n <= 8 の全一般区画・全局面・全合法手について、check_local の行事前計算式と apply_move_spec の完全一致確認
    {
        bool all_eq = true;
        uint64_t transitions_checked = 0;
        Tuple6 zero_b{0, 0, 0, 0, 0, 0};
        for (int n = 2; n <= 8 && all_eq; ++n) {
            for (int A = 1; A < n && all_eq; ++A) {
                int B = n - A;
                auto tuples_A = generate_tuples6(A);
                auto tuples_B = generate_tuples6(B);
                for (uint64_t ra = 0; ra < tuples_A.size() && all_eq; ++ra) {
                    const Tuple6& a = tuples_A[ra];
                    for (int hole = 0; hole < 6 && all_eq; ++hole) {
                        if (a[hole] == 0) continue;
                        MoveResult mr0 = apply_move_spec(a, zero_b, hole);
                        for (uint64_t rb = 0; rb < tuples_B.size(); ++rb) {
                            const Tuple6& b = tuples_B[rb];
                            MoveResult spec = apply_move_spec(a, b, hole);
                            uint64_t spec_idx = block_index_spec(spec.next_a, spec.next_A, spec.next_b, spec.next_B);

                            int fast_dstA = 0, fast_dstB = 0;
                            uint64_t fast_idx = 0;
                            if (mr0.same_turn) {
                                int Ap = mr0.next_A;
                                int added_b = mr0.next_B;
                                int Bp = B + added_b;
                                uint64_t ra_ap = rank6_fast(mr0.next_a, Ap);
                                uint64_t rb_bp = (added_b == 0)
                                    ? rb
                                    : rank6_fast(Tuple6{
                                          uint8_t(b[0] + mr0.next_b[0]), uint8_t(b[1] + mr0.next_b[1]),
                                          uint8_t(b[2] + mr0.next_b[2]), uint8_t(b[3] + mr0.next_b[3]),
                                          uint8_t(b[4] + mr0.next_b[4]), uint8_t(b[5] + mr0.next_b[5])}, Bp);
                                fast_dstA = Ap;
                                fast_dstB = Bp;
                                fast_idx = ra_ap * COMB.N6(Bp) + rb_bp;
                            } else {
                                int added_b = mr0.next_A;
                                int Ap = mr0.next_B;
                                int Bp = B + added_b;
                                uint64_t ra_ap = rank6_fast(mr0.next_b, Ap);
                                uint64_t rb_bp = (added_b == 0)
                                    ? rb
                                    : rank6_fast(Tuple6{
                                          uint8_t(b[0] + mr0.next_a[0]), uint8_t(b[1] + mr0.next_a[1]),
                                          uint8_t(b[2] + mr0.next_a[2]), uint8_t(b[3] + mr0.next_a[3]),
                                          uint8_t(b[4] + mr0.next_a[4]), uint8_t(b[5] + mr0.next_a[5])}, Bp);
                                fast_dstA = Bp;
                                fast_dstB = Ap;
                                fast_idx = rb_bp * COMB.N6(Ap) + ra_ap;
                            }

                            if (mr0.same_turn != spec.same_turn ||
                                fast_dstA != spec.next_A ||
                                fast_dstB != spec.next_B ||
                                fast_idx != spec_idx) {
                                all_eq = false;
                                break;
                            }
                            ++transitions_checked;
                        }
                    }
                }
            }
        }
        log.check(all_eq, "Exhaustive equivalence of check_local fast row-transition vs apply_move_spec (n<=8)",
                  "transitions=" + std::to_string(transitions_checked));
    }

    std::cout << "Total: passed=" << log.passed << ", failed=" << log.failed << "\n";
    return (log.failed == 0) ? 0 : 1;
}

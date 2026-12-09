#include "../src/mancala_common.hpp"

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace mancala;
namespace fs = std::filesystem;

namespace {

struct TestLogger {
    std::ofstream ofs;
    int passed = 0;
    int failed = 0;

    explicit TestLogger(const std::string& path) {
        if (!path.empty()) {
            fs::path p(path);
            if (p.has_parent_path()) {
                std::error_code ec;
                fs::create_directories(p.parent_path(), ec);
            }
            ofs.open(p, std::ios::binary | std::ios::trunc);
        }
    }

    void record(bool cond, const std::string& name, const std::string& detail = "") {
        if (cond) {
            ++passed;
            std::string msg = "[PASS] " + name;
            if (!detail.empty()) msg += " | " + detail;
            std::cout << msg << "\n";
            if (ofs) {
                ofs << msg << "\n";
                ofs.flush();
            }
        } else {
            ++failed;
            std::string msg = "[FAIL] " + name;
            if (!detail.empty()) msg += " | " + detail;
            std::cerr << msg << "\n";
            if (ofs) {
                ofs << msg << "\n";
                ofs.flush();
            }
        }
    }
};

std::string read_text_file(const fs::path& p) {
    std::ifstream ifs(p, std::ios::binary);
    if (!ifs) return "";
    return std::string((std::istreambuf_iterator<char>(ifs)),
                       std::istreambuf_iterator<char>());
}

int run_cmd(const std::string& cmd) {
#ifdef _WIN32
    // Windows cmd.exe /S /C rule: wrap whole command in outer quotes if it contains quotes
    std::string wrapped = "\"" + cmd + "\"";
    return std::system(wrapped.c_str());
#else
    return std::system(cmd.c_str());
#endif
}

void copy_tree(const fs::path& src, const fs::path& dst) {
    std::error_code ec;
    fs::remove_all(dst, ec);
    fs::copy(src, dst, fs::copy_options::recursive, ec);
}

void flip_bit(uint8_t* data, uint64_t idx) {
    data[idx >> 3] ^= static_cast<uint8_t>(1u << (idx & 7u));
}

} // namespace

int main(int argc, char** argv) {
    fs::path bin_dir = ".";
    std::string out_log;
    for (int i = 1; i + 1 < argc; ++i) {
        std::string a = argv[i];
        if (a == "--bin-dir") {
            bin_dir = argv[++i];
        } else if (a == "--out") {
            out_log = argv[++i];
        }
    }

#ifdef _WIN32
    std::string exe_ext = ".exe";
#else
    std::string exe_ext = "";
#endif

    std::string solver_bin = (bin_dir / ("ref_solver" + exe_ext)).string();
    std::string checker_bin = (bin_dir / ("check_local" + exe_ext)).string();

    TestLogger log(out_log);

    fs::path work_root = fs::temp_directory_path() / "mancala_indep_integration_work";
    std::error_code ec;
    fs::remove_all(work_root, ec);
    fs::create_directories(work_root, ec);

    // -------------------------------------------------------------------------
    // 1. ref_solver シングルスレッド (.bits) vs マルチスレッド (.bits.z) 一致試験 (N=10)
    // -------------------------------------------------------------------------
    fs::path dir_n10_raw = work_root / "n10_raw";
    fs::path dir_n10_z   = work_root / "n10_z";
    {
        int rc1 = run_cmd("\"" + solver_bin + "\" --max-n 10 --threads 1 --out \"" + dir_n10_raw.string() + "\"");
        int rc2 = run_cmd("\"" + solver_bin + "\" --max-n 10 --threads 4 --compress --out \"" + dir_n10_z.string() + "\"");
        std::string m1 = read_text_file(dir_n10_raw / "manifest.tsv");
        std::string m2 = read_text_file(dir_n10_z / "manifest.tsv");
        bool ok = (rc1 == 0) && (rc2 == 0) && !m1.empty() && (m1 == m2);
        log.record(ok, "ref_solver N=10 determinism (1-thread .bits vs 4-thread .bits.z manifest identical)",
                   "manifest_bytes=" + std::to_string(m1.size()));
    }

    // -------------------------------------------------------------------------
    // 2. ref_solver (N=16, .bits) -> check_local 全件照合試験 (30,421,755 局面)
    // -------------------------------------------------------------------------
    fs::path dir_n16_raw = work_root / "n16_raw";
    {
        int rc_solve = run_cmd("\"" + solver_bin + "\" --max-n 16 --threads 4 --out \"" + dir_n16_raw.string() + "\"");
        fs::path clog = work_root / "check_n16_raw.log";
        int rc_check = run_cmd("\"" + checker_bin + "\" --dir \"" + dir_n16_raw.string() +
                               "\" --log \"" + clog.string() + "\" --threads 4 --mem-gb 2");
        std::string ltxt = read_text_file(clog);
        bool ok = (rc_solve == 0) && (rc_check == 0) &&
                  (ltxt.find("checked_blocks=153\t") != std::string::npos) &&
                  (ltxt.find("checked_positions=30421755\t") != std::string::npos) &&
                  (ltxt.find("mismatches=0\tmanifest_errors=0\tfailed_blocks=0\t") != std::string::npos) &&
                  (ltxt.find("RESULT=PASS") != std::string::npos);
        log.record(ok, "ref_solver N=16 (.bits, 153 blocks, 30,421,755 positions) verified PASS by check_local");
    }

    // -------------------------------------------------------------------------
    // 3. ref_solver (N=16, .bits.z) -> check_local 層範囲 (--from-n/--to-n) + 途中再開 (Resume) 試験
    // -------------------------------------------------------------------------
    fs::path dir_n16_z = work_root / "n16_z";
    {
        int rc_solve = run_cmd("\"" + solver_bin + "\" --max-n 16 --threads 4 --compress --out \"" + dir_n16_z.string() + "\"");
        std::string m_raw = read_text_file(dir_n16_raw / "manifest.tsv");
        std::string m_z   = read_text_file(dir_n16_z / "manifest.tsv");

        fs::path rlog = work_root / "check_n16_resume.log";
        // 前半 n=0..10 (66区画) を実行
        int rc_part1 = run_cmd("\"" + checker_bin + "\" --dir \"" + dir_n16_z.string() +
                               "\" --log \"" + rlog.string() + "\" --threads 4 --mem-gb 2 --from-n 0 --to-n 10");
        // 強制終了で末尾に不完全行が残った状態を模擬
        {
            std::ofstream trunc_sim(rlog, std::ios::binary | std::ios::app);
            trunc_sim << "BLOCK\tn=11\tA=0\tB=11\tpositions=4368"; // 改行なしで途切れている
        }
        // n=0..16 で再開 -> 66区画スキップ、残り87区画を検査して PASS になること
        int rc_part2 = run_cmd("\"" + checker_bin + "\" --dir \"" + dir_n16_z.string() +
                               "\" --log \"" + rlog.string() + "\" --threads 4 --mem-gb 2 --from-n 0 --to-n 16");
        std::string ltxt = read_text_file(rlog);
        bool ok = (rc_solve == 0) && (m_raw == m_z) && (rc_part1 == 0) && (rc_part2 == 0) &&
                  (ltxt.find("checked_blocks=87\tskipped_blocks=66\t") != std::string::npos) &&
                  (ltxt.find("resumed_positions=646646\t") != std::string::npos) &&
                  (ltxt.find("RESULT=PASS") != std::string::npos);
        log.record(ok, "check_local (.bits.z, N=16) layer range (--from-n/--to-n) and interrupted resume PASS",
                   "skipped=66, checked=87");
    }

    // -------------------------------------------------------------------------
    // 4. check_local 極小メモリ予算での LRU キャッシュ解放試験
    // -------------------------------------------------------------------------
    {
        fs::path lru_log = work_root / "check_n10_lru.log";
        // --mem-gb 0.00005 (約46KB) で LRU eviction を毎区画発生させながら N=10 (.bits.z) を全件検査
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + dir_n10_z.string() +
                         "\" --log \"" + lru_log.string() + "\" --threads 4 --mem-gb 0.00005");
        std::string ltxt = read_text_file(lru_log);
        bool ok = (rc == 0) &&
                  (ltxt.find("checked_blocks=66\t") != std::string::npos) &&
                  (ltxt.find("RESULT=PASS") != std::string::npos);
        log.record(ok, "check_local LRU cache eviction under tight --mem-gb budget PASS");
    }

    // -------------------------------------------------------------------------
    // 5. 変異試験 A: 一般区画 (5, 5) の1ビット反転 (.bits, 目録そのまま) -> FAIL & 反転局面報告
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_bitflip_raw";
        copy_tree(dir_n10_raw, mut_dir);

        Tuple6 target_a{0, 1, 1, 1, 1, 1};
        Tuple6 target_b{1, 1, 0, 1, 1, 1};
        uint64_t idx = block_index_spec(target_a, 5, target_b, 5);
        uint64_t exp_bytes = (COMB.N6(5) * COMB.N6(5) + 7u) / 8u;

        std::vector<uint8_t> data;
        std::string used, err;
        bool rok = read_block_file(mut_dir, 10, 5, 5, exp_bytes, data, used, err);
        flip_bit(data.data(), idx);
        bool wok = rok && write_raw_file(mut_dir / block_rel_path(10, 5, 5, false), data.data(), data.size(), err);

        fs::path mlog = work_root / "mut_bitflip_raw.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);
        std::string expected_pos_str = "pos=" + format_pos12(target_a, target_b);

        bool ok = wok && (rc != 0) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=10\tA=5\tB=5\tindex=" + std::to_string(idx) + "\t" + expected_pos_str) != std::string::npos);
        log.record(ok, "Mutation 1: 1-bit flip in .bits (5,5) detected as FAIL and exact position reported",
                   expected_pos_str + ", idx=" + std::to_string(idx));
    }

    // -------------------------------------------------------------------------
    // 6. 変異試験 B: 1ビット反転 + 目録の wins/sha256 まで偽造した表 -> 遷移検査で必ず FAIL & 局面報告
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_bitflip_forged_manifest";
        copy_tree(dir_n10_raw, mut_dir);

        Tuple6 target_a{2, 0, 1, 0, 2, 0};
        Tuple6 target_b{0, 2, 0, 1, 0, 2};
        uint64_t positions = COMB.N6(5) * COMB.N6(5);
        uint64_t exp_bytes = (positions + 7u) / 8u;
        uint64_t idx = block_index_spec(target_a, 5, target_b, 5);

        std::vector<uint8_t> data;
        std::string used, err;
        bool rok = read_block_file(mut_dir, 10, 5, 5, exp_bytes, data, used, err);
        flip_bit(data.data(), idx);
        bool wok = rok && write_raw_file(mut_dir / block_rel_path(10, 5, 5, false), data.data(), data.size(), err);

        // 目録も偽造して wins と sha256 を一致させる（ハッシュ検査だけでは通ってしまう状態を作る）
        std::vector<ManifestEntry> entries;
        bool mok = wok && read_manifest(mut_dir / "manifest.tsv", entries, err);
        for (auto& e : entries) {
            if (e.A == 5 && e.B == 5) {
                e.wins = count_wins(data.data(), positions);
                e.sha256 = sha256_hex(data.data(), data.size());
            }
        }
        mok = mok && write_manifest(mut_dir / "manifest.tsv", entries, err);

        fs::path mlog = work_root / "mut_bitflip_forged.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);
        std::string expected_pos_str = "pos=" + format_pos12(target_a, target_b);

        bool ok = mok && (rc != 0) &&
                  (ltxt.find("manifest_errors=0\t") != std::string::npos) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=10\tA=5\tB=5\tindex=" + std::to_string(idx) + "\t" + expected_pos_str) != std::string::npos);
        log.record(ok, "Mutation 2: 1-bit flip with forged manifest sha256/wins still caught by game-rule check",
                   expected_pos_str);

        // 同じ目録偽造付き1ビット反転表を極小メモリ予算（マルチパスバッチ分割モード）で検査しても同じ反転局面を検出すること
        fs::path mlog_mp = work_root / "mut_bitflip_forged_multipass.log";
        int rc_mp = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                            "\" --log \"" + mlog_mp.string() + "\" --threads 4 --mem-gb 0.00002");
        std::string ltxt_mp = read_text_file(mlog_mp);
        bool ok_mp = mok && (rc_mp != 0) &&
                     (ltxt_mp.find("manifest_errors=0\t") != std::string::npos) &&
                     (ltxt_mp.find("RESULT=FAIL") != std::string::npos) &&
                     (ltxt_mp.find("MISMATCH\tn=10\tA=5\tB=5\tindex=" + std::to_string(idx) + "\t" + expected_pos_str) != std::string::npos);
        log.record(ok_mp, "Mutation 2b: Multi-pass memory-bounded mode detects exact same 1-bit flip with forged manifest",
                   expected_pos_str);
    }

    // -------------------------------------------------------------------------
    // 7. 変異試験 C: 圧縮表 (.bits.z) の中身1ビット反転 -> FAIL & 反転局面報告
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_bitflip_zlib";
        copy_tree(dir_n10_z, mut_dir);

        Tuple6 target_a{1, 0, 2, 0, 1, 0};
        Tuple6 target_b{1, 1, 1, 1, 1, 1};
        uint64_t exp_bytes = (COMB.N6(4) * COMB.N6(6) + 7u) / 8u;
        uint64_t idx = block_index_spec(target_a, 4, target_b, 6);

        std::vector<uint8_t> data;
        std::string used, err;
        bool rok = read_block_file(mut_dir, 10, 4, 6, exp_bytes, data, used, err);
        flip_bit(data.data(), idx);
        bool wok = rok && write_zlib_file(mut_dir / block_rel_path(10, 4, 6, true), data.data(), data.size(), err);

        fs::path mlog = work_root / "mut_bitflip_zlib.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);
        std::string expected_pos_str = "pos=" + format_pos12(target_a, target_b);

        bool ok = wok && (rc != 0) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=10\tA=4\tB=6\tindex=" + std::to_string(idx) + "\t" + expected_pos_str) != std::string::npos);
        log.record(ok, "Mutation 3: 1-bit flip inside compressed .bits.z (4,6) detected as FAIL & position reported",
                   expected_pos_str);
    }

    // -------------------------------------------------------------------------
    // 8. 変異試験 D: 基底区画 A=0 (0,6) と B=0 (6,0) の1ビット反転（目録偽造込み） -> FAIL & 局面報告
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_terminal_blocks";
        copy_tree(dir_n10_raw, mut_dir);

        Tuple6 zero6{0, 0, 0, 0, 0, 0};
        Tuple6 ones6{1, 1, 1, 1, 1, 1};
        uint64_t positions = COMB.N6(6);
        uint64_t exp_bytes = (positions + 7u) / 8u;
        uint64_t idx_06 = block_index_spec(zero6, 0, ones6, 6);
        uint64_t idx_60 = block_index_spec(ones6, 6, zero6, 0);

        std::vector<uint8_t> d06, d60;
        std::string used, err;
        bool ok_io = read_block_file(mut_dir, 6, 0, 6, exp_bytes, d06, used, err) &&
                     read_block_file(mut_dir, 6, 6, 0, exp_bytes, d60, used, err);
        flip_bit(d06.data(), idx_06); // 1 -> 0
        flip_bit(d60.data(), idx_60); // 0 -> 1
        ok_io = ok_io &&
                write_raw_file(mut_dir / block_rel_path(6, 0, 6, false), d06.data(), d06.size(), err) &&
                write_raw_file(mut_dir / block_rel_path(6, 6, 0, false), d60.data(), d60.size(), err);

        std::vector<ManifestEntry> entries;
        ok_io = ok_io && read_manifest(mut_dir / "manifest.tsv", entries, err);
        for (auto& e : entries) {
            if (e.A == 0 && e.B == 6) {
                e.wins = count_wins(d06.data(), positions);
                e.sha256 = sha256_hex(d06.data(), d06.size());
            } else if (e.A == 6 && e.B == 0) {
                e.wins = count_wins(d60.data(), positions);
                e.sha256 = sha256_hex(d60.data(), d60.size());
            }
        }
        ok_io = ok_io && write_manifest(mut_dir / "manifest.tsv", entries, err);

        fs::path mlog = work_root / "mut_terminal.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);

        bool ok = ok_io && (rc != 0) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=6\tA=0\tB=6\tindex=" + std::to_string(idx_06) +
                             "\tpos=" + format_pos12(zero6, ones6) + "\trecorded=0\texpected=1") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=6\tA=6\tB=0\tindex=" + std::to_string(idx_60) +
                             "\tpos=" + format_pos12(ones6, zero6) + "\trecorded=1\texpected=0") != std::string::npos);
        log.record(ok, "Mutation 4: 1-bit flip in terminal blocks A=0 (0,6) and B=0 (6,0) detected as FAIL");
    }

    // -------------------------------------------------------------------------
    // 9. 変異試験 E: 区画ファイルの入れ替え（同サイズ (4,6) <-> (6,4)） -> FAIL
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_swap_same_size";
        copy_tree(dir_n10_z, mut_dir);

        fs::path p46 = mut_dir / block_rel_path(10, 4, 6, true);
        fs::path p64 = mut_dir / block_rel_path(10, 6, 4, true);
        fs::path ptmp = mut_dir / "swap_tmp.bits.z";
        fs::rename(p46, ptmp, ec);
        bool sw_ok = !ec;
        fs::rename(p64, p46, ec);
        sw_ok = sw_ok && !ec;
        fs::rename(ptmp, p64, ec);
        sw_ok = sw_ok && !ec;

        fs::path mlog = work_root / "mut_swap_same.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);

        bool ok = sw_ok && (rc != 0) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("MISMATCH\tn=10\tA=4\tB=6\t") != std::string::npos);
        log.record(ok, "Mutation 5a: Swapped same-size block files (4,6) <-> (6,4) detected as FAIL");
    }

    // -------------------------------------------------------------------------
    // 10. 変異試験 F: 区画ファイルの入れ替え（異サイズ (3,7) <-> (5,5)） -> FAIL
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_swap_diff_size";
        copy_tree(dir_n10_raw, mut_dir);

        fs::path p37 = mut_dir / block_rel_path(10, 3, 7, false);
        fs::path p55 = mut_dir / block_rel_path(10, 5, 5, false);
        fs::path ptmp = mut_dir / "swap_tmp.bits";
        fs::rename(p37, ptmp, ec);
        bool sw_ok = !ec;
        fs::rename(p55, p37, ec);
        sw_ok = sw_ok && !ec;
        fs::rename(ptmp, p55, ec);
        sw_ok = sw_ok && !ec;

        fs::path mlog = work_root / "mut_swap_diff.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);

        bool ok = sw_ok && (rc != 0) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos) &&
                  (ltxt.find("Raw byte size mismatch") != std::string::npos);
        log.record(ok, "Mutation 5b: Swapped different-size block files (3,7) <-> (5,5) detected as FAIL");
    }

    // -------------------------------------------------------------------------
    // 11. 変異試験 G: 目録 manifest.tsv の sha256 を1文字変えたもの -> FAIL
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_manifest_sha";
        copy_tree(dir_n10_z, mut_dir);

        std::vector<ManifestEntry> entries;
        std::string err;
        bool mok = read_manifest(mut_dir / "manifest.tsv", entries, err);
        for (auto& e : entries) {
            if (e.A == 5 && e.B == 5) {
                e.sha256[0] = (e.sha256[0] == '0') ? '1' : '0';
            }
        }
        mok = mok && write_manifest(mut_dir / "manifest.tsv", entries, err);

        fs::path mlog = work_root / "mut_manifest_sha.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);

        bool ok = mok && (rc != 0) &&
                  (ltxt.find("Manifest sha256 mismatch") != std::string::npos) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos);
        log.record(ok, "Mutation 6: 1-char altered sha256 in manifest.tsv detected as FAIL");
    }

    // -------------------------------------------------------------------------
    // 12. 変異試験 H: 最後のバイトの余りビットを非ゼロにしたもの -> FAIL
    // -------------------------------------------------------------------------
    {
        fs::path mut_dir = work_root / "mut_padding_bit";
        copy_tree(dir_n10_raw, mut_dir);

        // 区画 (2,2): N6(2)*N6(2) = 21*21 = 441 bits -> 56 bytes, 最終バイトは下位1ビットのみ使用
        uint64_t exp_bytes = (COMB.N6(2) * COMB.N6(2) + 7u) / 8u;
        std::vector<uint8_t> data;
        std::string used, err;
        bool rok = read_block_file(mut_dir, 4, 2, 2, exp_bytes, data, used, err);
        data.back() |= 0x80u;
        bool wok = rok && write_raw_file(mut_dir / block_rel_path(4, 2, 2, false), data.data(), data.size(), err);

        fs::path mlog = work_root / "mut_padding_bit.log";
        int rc = run_cmd("\"" + checker_bin + "\" --dir \"" + mut_dir.string() +
                         "\" --log \"" + mlog.string() + "\" --threads 4 --mem-gb 1");
        std::string ltxt = read_text_file(mlog);

        bool ok = wok && (rc != 0) &&
                  (ltxt.find("Non-zero unused padding bits") != std::string::npos) &&
                  (ltxt.find("RESULT=FAIL") != std::string::npos);
        log.record(ok, "Mutation 7: Non-zero unused padding bit in last byte of (2,2) detected as FAIL");
    }

    fs::remove_all(work_root, ec);

    std::cout << "Integration & Mutation Total: passed=" << log.passed << ", failed=" << log.failed << "\n";
    return (log.failed == 0) ? 0 : 1;
}

#ifndef MANCALA_COMMON_HPP
#define MANCALA_COMMON_HPP

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include <zlib.h>

namespace mancala {

using Tuple6 = std::array<uint8_t, 6>;

constexpr int MAX_STONES_SUPPORTED = 64;

struct CombTable {
    uint64_t C[MAX_STONES_SUPPORTED + 16][16]{};

    constexpr CombTable() {
        for (int n = 0; n < MAX_STONES_SUPPORTED + 16; ++n) {
            C[n][0] = 1;
            for (int k = 1; k < 16 && k <= n; ++k) {
                C[n][k] = C[n - 1][k - 1] + C[n - 1][k];
            }
        }
    }

    // N(p, r) = C(r + p - 1, p - 1) (r stones into p holes, p >= 1, r >= 0)
    constexpr uint64_t N(int p, int r) const {
        if (r < 0 || p < 1) return 0;
        return C[r + p - 1][p - 1];
    }

    // N6(m) = N(6, m) = C(m + 5, 5)
    constexpr uint64_t N6(int m) const {
        return N(6, m);
    }
};

inline constexpr CombTable COMB{};

// format.md の定義式そのままの順位関数:
// r_m(x) = sum_{j=1..5} sum_{v=0..x_j - 1} N(6 - j, m - (x1 + ... + x_{j-1}) - v)
inline uint64_t rank6_spec(const Tuple6& x, int m) {
    uint64_t r = 0;
    int prefix = 0;
    for (int j = 1; j <= 5; ++j) {
        int xj = x[j - 1];
        for (int v = 0; v < xj; ++v) {
            r += COMB.N(6 - j, m - prefix - v);
        }
        prefix += xj;
    }
    return r;
}

// 組合せ恒等式 sum_{v=0..x_j-1} C(rem - v + k - 1, k - 1) = C(rem + k, k) - C(rem - x_j + k, k)
// による等価な O(1) 順位関数（単体試験で rank6_spec との完全一致を検証する）
inline uint64_t rank6_fast(const Tuple6& x, int m) {
    uint64_t r = 0;
    int rem = m;
    for (int j = 1; j <= 5; ++j) {
        int xj = x[j - 1];
        if (xj > 0) {
            int k = 6 - j;
            r += COMB.C[rem + k][k] - COMB.C[rem - xj + k][k];
            rem -= xj;
        }
    }
    return r;
}

// 0始まりの辞書順順位 r から和が m の6つ組 x を復元する
inline Tuple6 unrank6(int m, uint64_t r) {
    Tuple6 x{0, 0, 0, 0, 0, 0};
    int rem = m;
    for (int j = 1; j <= 5; ++j) {
        int p = 6 - j;
        for (int v = 0; v <= rem; ++v) {
            uint64_t cnt = COMB.N(p, rem - v);
            if (r < cnt) {
                x[j - 1] = static_cast<uint8_t>(v);
                rem -= v;
                break;
            }
            r -= cnt;
        }
    }
    x[5] = static_cast<uint8_t>(rem);
    return x;
}

// 和が m の6つ組を辞書順（すなわち r = 0 .. N6(m)-1 の順）にすべて生成する
inline std::vector<Tuple6> generate_tuples6(int m) {
    uint64_t total = COMB.N6(m);
    std::vector<Tuple6> out;
    out.reserve(static_cast<size_t>(total));
    for (int x0 = 0; x0 <= m; ++x0) {
        int r0 = m - x0;
        for (int x1 = 0; x1 <= r0; ++x1) {
            int r1 = r0 - x1;
            for (int x2 = 0; x2 <= r1; ++x2) {
                int r2 = r1 - x2;
                for (int x3 = 0; x3 <= r2; ++x3) {
                    int r3 = r2 - x3;
                    for (int x4 = 0; x4 <= r3; ++x4) {
                        int x5 = r3 - x4;
                        out.push_back(Tuple6{
                            static_cast<uint8_t>(x0),
                            static_cast<uint8_t>(x1),
                            static_cast<uint8_t>(x2),
                            static_cast<uint8_t>(x3),
                            static_cast<uint8_t>(x4),
                            static_cast<uint8_t>(x5)
                        });
                    }
                }
            }
        }
    }
    return out;
}

inline int sum6(const Tuple6& x) {
    return int(x[0]) + int(x[1]) + int(x[2]) + int(x[3]) + int(x[4]) + int(x[5]);
}

// 区画 (A, B) 内の番号 i = r_A(a) * N6(B) + r_B(b) （定義式版）
inline uint64_t block_index_spec(const Tuple6& a, int A, const Tuple6& b, int B) {
    return rank6_spec(a, A) * COMB.N6(B) + rank6_spec(b, B);
}

// ルールの正本 (docs/rules.md) どおりの1手着手
struct MoveResult {
    Tuple6 next_a;     // 着手後の手番の人から見た自陣
    Tuple6 next_b;     // 着手後の手番の人から見た相手陣
    int next_A;        // sum(next_a)
    int next_B;        // sum(next_b)
    bool same_turn;    // 連続着手なら true
};

inline MoveResult apply_move_spec(const Tuple6& a, const Tuple6& b, int hole_idx) {
    Tuple6 ap = a;
    Tuple6 bp = b;
    int k = ap[hole_idx];
    ap[hole_idx] = 0;

    // 14箇所のリング:
    // 0..5: 自陣の穴1..6
    // 6:    自分のゴール
    // 7..12: 相手の穴1..6
    // 13:   相手のゴール
    for (int j = 1; j <= k; ++j) {
        int p = (hole_idx + j) % 14;
        if (p < 6) {
            ap[p] = static_cast<uint8_t>(ap[p] + 1);
        } else if (p == 6) {
            // 自分のゴール（盤から除かれる）
        } else if (p < 13) {
            bp[p - 7] = static_cast<uint8_t>(bp[p - 7] + 1);
        } else {
            // p == 13: 相手のゴール（盤から除かれる）
        }
    }

    // 最後の1個 (j = k) が位置 6 または 13 なら連続着手
    bool same = ((hole_idx + k) % 7 == 6);
    MoveResult res{};
    res.same_turn = same;
    if (same) {
        res.next_a = ap;
        res.next_b = bp;
        res.next_A = sum6(ap);
        res.next_B = sum6(bp);
    } else {
        res.next_a = bp;
        res.next_b = ap;
        res.next_A = sum6(bp);
        res.next_B = sum6(ap);
    }
    return res;
}

// ビット操作（LSB 先: 第 floor(i/8) バイトの下位から (i mod 8) ビット目）
inline uint8_t get_bit(const uint8_t* data, uint64_t idx) {
    return static_cast<uint8_t>((data[idx >> 3] >> (idx & 7u)) & 1u);
}

inline void set_bit_1(uint8_t* data, uint64_t idx) {
    data[idx >> 3] |= static_cast<uint8_t>(1u << (idx & 7u));
}

// 最後のバイトの余りビットが 0 であることを確かめる
inline bool check_unused_bits_zero(const uint8_t* data, uint64_t positions, uint64_t byte_len) {
    uint64_t expected_bytes = (positions + 7u) / 8u;
    if (byte_len != expected_bytes) return false;
    if (positions == 0) return true;
    unsigned rem = static_cast<unsigned>(positions & 7u);
    if (rem == 0) return true;
    uint8_t mask = static_cast<uint8_t>(0xFFu << rem);
    return (data[expected_bytes - 1] & mask) == 0;
}

// 有効ビット範囲 [0, positions) 内の 1 の個数（wins）を数える
inline uint64_t count_wins(const uint8_t* data, uint64_t positions) {
    uint64_t full_bytes = positions / 8u;
    uint64_t wins = 0;
    uint64_t i = 0;
    for (; i + 8 <= full_bytes; i += 8) {
        uint64_t word = 0;
        std::memcpy(&word, data + i, 8);
        wins += static_cast<uint64_t>(__builtin_popcountll(word));
    }
    for (; i < full_bytes; ++i) {
        wins += static_cast<uint64_t>(__builtin_popcount(static_cast<unsigned>(data[i])));
    }
    unsigned rem = static_cast<unsigned>(positions & 7u);
    if (rem != 0) {
        uint8_t last = static_cast<uint8_t>(data[full_bytes] & ((1u << rem) - 1u));
        wins += static_cast<uint64_t>(__builtin_popcount(static_cast<unsigned>(last)));
    }
    return wins;
}

// FIPS 180-4 SHA-256 実装
class Sha256 {
public:
    Sha256() { reset(); }

    void reset() {
        state_[0] = 0x6a09e667u;
        state_[1] = 0xbb67ae85u;
        state_[2] = 0x3c6ef372u;
        state_[3] = 0xa54ff53au;
        state_[4] = 0x510e527fu;
        state_[5] = 0x9b05688cu;
        state_[6] = 0x1f83d9abu;
        state_[7] = 0x5be0cd19u;
        total_bytes_ = 0;
        buf_len_ = 0;
    }

    void update(const uint8_t* data, size_t len) {
        total_bytes_ += len;
        size_t offset = 0;
        if (buf_len_ > 0) {
            size_t take = std::min(len, 64 - buf_len_);
            std::memcpy(buf_ + buf_len_, data, take);
            buf_len_ += take;
            offset += take;
            if (buf_len_ == 64) {
                transform(buf_);
                buf_len_ = 0;
            }
        }
        while (offset + 64 <= len) {
            transform(data + offset);
            offset += 64;
        }
        if (offset < len) {
            buf_len_ = len - offset;
            std::memcpy(buf_, data + offset, buf_len_);
        }
    }

    std::string finish_hex() {
        uint64_t total_bits = total_bytes_ * 8u;
        uint8_t pad_first = 0x80u;
        update(&pad_first, 1);
        uint8_t zero = 0x00u;
        while (buf_len_ != 56) {
            update(&zero, 1);
        }
        uint8_t len_be[8];
        for (int i = 0; i < 8; ++i) {
            len_be[7 - i] = static_cast<uint8_t>((total_bits >> (i * 8)) & 0xFFu);
        }
        update(len_be, 8);

        static constexpr char HEX[] = "0123456789abcdef";
        std::string out(64, '0');
        for (int i = 0; i < 8; ++i) {
            uint32_t w = state_[i];
            out[i * 8 + 0] = HEX[(w >> 28) & 0xFu];
            out[i * 8 + 1] = HEX[(w >> 24) & 0xFu];
            out[i * 8 + 2] = HEX[(w >> 20) & 0xFu];
            out[i * 8 + 3] = HEX[(w >> 16) & 0xFu];
            out[i * 8 + 4] = HEX[(w >> 12) & 0xFu];
            out[i * 8 + 5] = HEX[(w >> 8) & 0xFu];
            out[i * 8 + 6] = HEX[(w >> 4) & 0xFu];
            out[i * 8 + 7] = HEX[w & 0xFu];
        }
        return out;
    }

private:
    uint32_t state_[8]{};
    uint64_t total_bytes_ = 0;
    uint8_t buf_[64]{};
    size_t buf_len_ = 0;

    static constexpr uint32_t rotr(uint32_t x, unsigned n) {
        return (x >> n) | (x << (32 - n));
    }

    void transform(const uint8_t block[64]) {
        static constexpr uint32_t K[64] = {
            0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
            0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
            0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
            0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
            0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
            0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
            0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u,
            0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
            0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
            0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
            0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u,
            0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
            0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u,
            0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
            0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
            0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
        };
        uint32_t w[64];
        for (int i = 0; i < 16; ++i) {
            w[i] = (uint32_t(block[i * 4 + 0]) << 24) |
                   (uint32_t(block[i * 4 + 1]) << 16) |
                   (uint32_t(block[i * 4 + 2]) << 8) |
                   (uint32_t(block[i * 4 + 3]));
        }
        for (int i = 16; i < 64; ++i) {
            uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            uint32_t s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }

        uint32_t a = state_[0];
        uint32_t b = state_[1];
        uint32_t c = state_[2];
        uint32_t d = state_[3];
        uint32_t e = state_[4];
        uint32_t f = state_[5];
        uint32_t g = state_[6];
        uint32_t h = state_[7];

        for (int i = 0; i < 64; ++i) {
            uint32_t S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
            uint32_t ch = (e & f) ^ ((~e) & g);
            uint32_t temp1 = h + S1 + ch + K[i] + w[i];
            uint32_t S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
            uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            uint32_t temp2 = S0 + maj;

            h = g;
            g = f;
            f = e;
            e = d + temp1;
            d = c;
            c = b;
            b = a;
            a = temp1 + temp2;
        }

        state_[0] += a;
        state_[1] += b;
        state_[2] += c;
        state_[3] += d;
        state_[4] += e;
        state_[5] += f;
        state_[6] += g;
        state_[7] += h;
    }
};

inline std::string sha256_hex(const uint8_t* data, size_t len) {
    Sha256 ctx;
    ctx.update(data, len);
    return ctx.finish_hex();
}

// 区画の相対パスを生成: blocks/n{n:02d}/A{A:02d}_B{B:02d}.bits (または .bits.z)
inline std::string block_rel_path(int n, int A, int B, bool compressed) {
    char buf[128];
    std::snprintf(buf, sizeof(buf), "blocks/n%02d/A%02d_B%02d.%s",
                  n, A, B, compressed ? "bits.z" : "bits");
    return std::string(buf);
}

// 生バイト列の書き出し
inline bool write_raw_file(const std::filesystem::path& path, const uint8_t* data, size_t len, std::string& err) {
    std::error_code ec;
    if (path.has_parent_path()) {
        std::filesystem::create_directories(path.parent_path(), ec);
        if (ec) {
            err = "Failed to create directory: " + path.parent_path().string();
            return false;
        }
    }
    std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
    if (!ofs) {
        err = "Failed to open for write: " + path.string();
        return false;
    }
    constexpr size_t CHUNK = 16u * 1024u * 1024u;
    size_t pos = 0;
    while (pos < len) {
        size_t take = std::min(CHUNK, len - pos);
        ofs.write(reinterpret_cast<const char*>(data + pos), static_cast<std::streamsize>(take));
        if (!ofs) {
            err = "Write error on: " + path.string();
            return false;
        }
        pos += take;
    }
    ofs.close();
    if (!ofs) {
        err = "Close error on: " + path.string();
        return false;
    }
    return true;
}

// RFC 1950 zlib ストリーム (.bits.z) の書き出し（チャンク対応で大容量区画も安全）
inline bool write_zlib_file(const std::filesystem::path& path, const uint8_t* data, size_t len,
                            std::string& err, int level = Z_DEFAULT_COMPRESSION) {
    std::error_code ec;
    if (path.has_parent_path()) {
        std::filesystem::create_directories(path.parent_path(), ec);
        if (ec) {
            err = "Failed to create directory: " + path.parent_path().string();
            return false;
        }
    }
    std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
    if (!ofs) {
        err = "Failed to open for write: " + path.string();
        return false;
    }

    z_stream strm{};
    int ret = deflateInit(&strm, level);
    if (ret != Z_OK) {
        err = "deflateInit failed";
        return false;
    }

    constexpr size_t IN_CHUNK = 16u * 1024u * 1024u;
    constexpr size_t OUT_CHUNK = 4u * 1024u * 1024u;
    std::vector<uint8_t> out_buf(OUT_CHUNK);

    size_t pos = 0;
    do {
        size_t take = std::min(IN_CHUNK, len - pos);
        strm.avail_in = static_cast<uInt>(take);
        strm.next_in = const_cast<Bytef*>(reinterpret_cast<const Bytef*>(data + pos));
        pos += take;
        int flush = (pos == len) ? Z_FINISH : Z_NO_FLUSH;

        do {
            strm.avail_out = static_cast<uInt>(OUT_CHUNK);
            strm.next_out = out_buf.data();
            ret = deflate(&strm, flush);
            if (ret == Z_STREAM_ERROR) {
                deflateEnd(&strm);
                err = "deflate stream error";
                return false;
            }
            size_t have = OUT_CHUNK - strm.avail_out;
            if (have > 0) {
                ofs.write(reinterpret_cast<const char*>(out_buf.data()), static_cast<std::streamsize>(have));
                if (!ofs) {
                    deflateEnd(&strm);
                    err = "Write error on zlib output: " + path.string();
                    return false;
                }
            }
        } while (strm.avail_out == 0);
    } while (pos < len);

    deflateEnd(&strm);
    if (ret != Z_STREAM_END) {
        err = "deflate did not reach Z_STREAM_END";
        return false;
    }
    ofs.close();
    return static_cast<bool>(ofs);
}

// 区画ファイル (.bits または .bits.z) を読み込み、ちょうど expected_bytes の生バイト列を out_data に格納する
inline bool read_block_file(const std::filesystem::path& base_dir, int n, int A, int B,
                            uint64_t expected_bytes, std::vector<uint8_t>& out_data,
                            std::string& out_path_used, std::string& err) {
    std::filesystem::path raw_path = base_dir / block_rel_path(n, A, B, false);
    std::filesystem::path z_path = base_dir / block_rel_path(n, A, B, true);

    std::error_code ec;
    bool has_raw = std::filesystem::exists(raw_path, ec);
    bool has_z = std::filesystem::exists(z_path, ec);

    if (!has_raw && !has_z) {
        err = "Missing block file (.bits or .bits.z) for (" + std::to_string(A) + "," + std::to_string(B) + ")";
        return false;
    }

    if (has_raw) {
        out_path_used = raw_path.string();
        uint64_t fsize = std::filesystem::file_size(raw_path, ec);
        if (ec) {
            err = "Cannot stat file: " + raw_path.string();
            return false;
        }
        if (fsize != expected_bytes) {
            err = "Raw byte size mismatch in " + raw_path.string() + ": got " +
                  std::to_string(fsize) + ", expected " + std::to_string(expected_bytes);
            return false;
        }
        std::ifstream ifs(raw_path, std::ios::binary);
        if (!ifs) {
            err = "Failed to open: " + raw_path.string();
            return false;
        }
        out_data.resize(static_cast<size_t>(expected_bytes));
        constexpr size_t CHUNK = 16u * 1024u * 1024u;
        size_t pos = 0;
        while (pos < expected_bytes) {
            size_t take = std::min(CHUNK, static_cast<size_t>(expected_bytes) - pos);
            ifs.read(reinterpret_cast<char*>(out_data.data() + pos), static_cast<std::streamsize>(take));
            if (static_cast<size_t>(ifs.gcount()) != take) {
                err = "Short read on: " + raw_path.string();
                return false;
            }
            pos += take;
        }
        return true;
    }

    // .bits.z (RFC 1950 zlib stream) のストリーミング解凍
    out_path_used = z_path.string();
    std::ifstream ifs(z_path, std::ios::binary);
    if (!ifs) {
        err = "Failed to open: " + z_path.string();
        return false;
    }

    out_data.resize(static_cast<size_t>(expected_bytes));

    z_stream strm{};
    int ret = inflateInit(&strm); // default windowBits=15 -> RFC 1950 zlib format
    if (ret != Z_OK) {
        err = "inflateInit failed";
        return false;
    }

    constexpr size_t IN_CHUNK = 4u * 1024u * 1024u;
    constexpr size_t OUT_CHUNK = 4u * 1024u * 1024u;
    std::vector<uint8_t> in_buf(IN_CHUNK);
    std::vector<uint8_t> out_buf(OUT_CHUNK);

    size_t out_pos = 0;
    bool reached_stream_end = false;

    while (true) {
        ifs.read(reinterpret_cast<char*>(in_buf.data()), static_cast<std::streamsize>(IN_CHUNK));
        size_t got = static_cast<size_t>(ifs.gcount());
        if (got == 0) break;

        if (reached_stream_end) {
            inflateEnd(&strm);
            err = "Trailing bytes after zlib stream end in: " + z_path.string();
            return false;
        }

        strm.avail_in = static_cast<uInt>(got);
        strm.next_in = in_buf.data();

        do {
            strm.avail_out = static_cast<uInt>(OUT_CHUNK);
            strm.next_out = out_buf.data();
            ret = inflate(&strm, Z_NO_FLUSH);
            if (ret != Z_OK && ret != Z_STREAM_END) {
                inflateEnd(&strm);
                err = "zlib inflate error (" + std::to_string(ret) + ") in: " + z_path.string();
                return false;
            }
            size_t have = OUT_CHUNK - strm.avail_out;
            if (out_pos + have > expected_bytes) {
                inflateEnd(&strm);
                err = "Decompressed data exceeds expected bytes in: " + z_path.string();
                return false;
            }
            if (have > 0) {
                std::memcpy(out_data.data() + out_pos, out_buf.data(), have);
                out_pos += have;
            }
            if (ret == Z_STREAM_END) {
                reached_stream_end = true;
                if (strm.avail_in > 0) {
                    inflateEnd(&strm);
                    err = "Trailing bytes after zlib stream end in: " + z_path.string();
                    return false;
                }
                break;
            }
        } while (strm.avail_out == 0);
    }

    inflateEnd(&strm);
    if (!reached_stream_end) {
        err = "Truncated zlib stream in: " + z_path.string();
        return false;
    }
    if (out_pos != expected_bytes) {
        err = "Decompressed byte size mismatch in " + z_path.string() + ": got " +
              std::to_string(out_pos) + ", expected " + std::to_string(expected_bytes);
        return false;
    }
    return true;
}

// manifest.tsv の行データ
struct ManifestEntry {
    int n = 0;
    int A = 0;
    int B = 0;
    uint64_t positions = 0;
    uint64_t wins = 0;
    uint64_t bytes = 0;
    std::string sha256;
};

inline bool write_manifest(const std::filesystem::path& path,
                           const std::vector<ManifestEntry>& entries,
                           std::string& err) {
    std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
    if (!ofs) {
        err = "Failed to open manifest for write: " + path.string();
        return false;
    }
    ofs << "n\tA\tB\tpositions\twins\tbytes\tsha256\n";
    for (const auto& e : entries) {
        ofs << e.n << '\t'
            << e.A << '\t'
            << e.B << '\t'
            << e.positions << '\t'
            << e.wins << '\t'
            << e.bytes << '\t'
            << e.sha256 << '\n';
    }
    ofs.close();
    if (!ofs) {
        err = "Failed to flush manifest: " + path.string();
        return false;
    }
    return true;
}

inline bool parse_uint64_strict(const std::string& s, uint64_t& out) {
    if (s.empty()) return false;
    uint64_t val = 0;
    for (char c : s) {
        if (c < '0' || c > '9') return false;
        uint64_t d = static_cast<uint64_t>(c - '0');
        if (val > (UINT64_MAX - d) / 10u) return false;
        val = val * 10u + d;
    }
    out = val;
    return true;
}

inline bool is_lower_hex64(const std::string& s) {
    if (s.size() != 64) return false;
    for (char c : s) {
        bool ok = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
        if (!ok) return false;
    }
    return true;
}

inline bool read_manifest(const std::filesystem::path& path,
                          std::vector<ManifestEntry>& out_entries,
                          std::string& err) {
    out_entries.clear();
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) {
        err = "Failed to open manifest: " + path.string();
        return false;
    }
    std::string line;
    if (!std::getline(ifs, line)) {
        err = "Empty manifest: " + path.string();
        return false;
    }
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line != "n\tA\tB\tpositions\twins\tbytes\tsha256") {
        err = "Invalid manifest header: '" + line + "'";
        return false;
    }

    int line_no = 1;
    bool first = true;
    int prev_n = 0;
    int prev_A = 0;

    while (std::getline(ifs, line)) {
        ++line_no;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;

        std::vector<std::string> cols;
        size_t start = 0;
        while (true) {
            size_t tab = line.find('\t', start);
            if (tab == std::string::npos) {
                cols.push_back(line.substr(start));
                break;
            }
            cols.push_back(line.substr(start, tab - start));
            start = tab + 1;
        }
        if (cols.size() != 7) {
            err = "Manifest line " + std::to_string(line_no) + " does not have 7 tab-separated columns";
            return false;
        }

        uint64_t n_u = 0, A_u = 0, B_u = 0, pos_u = 0, wins_u = 0, bytes_u = 0;
        if (!parse_uint64_strict(cols[0], n_u) ||
            !parse_uint64_strict(cols[1], A_u) ||
            !parse_uint64_strict(cols[2], B_u) ||
            !parse_uint64_strict(cols[3], pos_u) ||
            !parse_uint64_strict(cols[4], wins_u) ||
            !parse_uint64_strict(cols[5], bytes_u)) {
            err = "Manifest line " + std::to_string(line_no) + " has invalid integer column";
            return false;
        }
        if (n_u > MAX_STONES_SUPPORTED || A_u + B_u != n_u) {
            err = "Manifest line " + std::to_string(line_no) + " violates A + B == n";
            return false;
        }
        if (!is_lower_hex64(cols[6])) {
            err = "Manifest line " + std::to_string(line_no) + " has invalid sha256 format";
            return false;
        }

        int n = static_cast<int>(n_u);
        int A = static_cast<int>(A_u);
        int B = static_cast<int>(B_u);

        if (!first) {
            if (n < prev_n || (n == prev_n && A <= prev_A)) {
                err = "Manifest line " + std::to_string(line_no) + " is not ordered by (n asc, A asc)";
                return false;
            }
        }
        first = false;
        prev_n = n;
        prev_A = A;

        ManifestEntry e;
        e.n = n;
        e.A = A;
        e.B = B;
        e.positions = pos_u;
        e.wins = wins_u;
        e.bytes = bytes_u;
        e.sha256 = cols[6];
        out_entries.push_back(std::move(e));
    }
    return true;
}

inline std::string format_pos12(const Tuple6& a, const Tuple6& b) {
    std::ostringstream oss;
    oss << "("
        << int(a[0]) << "," << int(a[1]) << "," << int(a[2]) << ","
        << int(a[3]) << "," << int(a[4]) << "," << int(a[5]) << ", "
        << int(b[0]) << "," << int(b[1]) << "," << int(b[2]) << ","
        << int(b[3]) << "," << int(b[4]) << "," << int(b[5]) << ")";
    return oss.str();
}

} // namespace mancala

#endif // MANCALA_COMMON_HPP

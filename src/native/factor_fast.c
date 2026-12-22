/*
 * Fast 64-bit integer factorization using modular-inverse trial division,
 * deterministic Miller-Rabin, Brent's Pollard rho (batched gcd), and a 2-digit
 * buffered formatter. Portable C99 (uses __uint128_t when available).
 * Apache-2.0.
 */
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const uint16_t SMALL_PRIMES[] = {
      3,   5,   7,  11,  13,  17,  19,  23,  29,  31,  37,  41,  43,  47,  53,  59,
     61,  67,  71,  73,  79,  83,  89,  97, 101, 103, 107, 109, 113, 127, 131, 137,
    139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227,
    229, 233, 239, 241, 251, 257, 263, 269, 271, 277, 281, 283, 293, 307, 311, 313,
    317, 331, 337, 347, 349, 353, 359, 367, 373, 379, 383, 389, 397, 401, 409, 419,
    421, 431, 433, 439, 443, 449, 457, 461, 463, 467, 479, 487, 491, 499, 503, 509,
    521, 523, 541, 547, 557, 563, 569, 571, 577, 587, 593, 599, 601, 607, 613, 617,
    619, 631, 641, 643, 647, 653, 659, 661, 673, 677, 683, 691, 701, 709, 719, 727,
    733, 739, 743, 751, 757, 761, 769, 773, 787, 797, 809, 811, 821, 823, 827, 829,
    839, 853, 857, 859, 863, 877, 881, 883, 887, 907, 911, 919, 929, 937, 941, 947,
    953, 967, 971, 977, 983, 991, 997
};
#define NUM_SMALL_PRIMES (sizeof(SMALL_PRIMES) / sizeof(SMALL_PRIMES[0]))

static uint32_t prime_invs32[NUM_SMALL_PRIMES];
static uint32_t prime_maxq32[NUM_SMALL_PRIMES];
static uint64_t prime_invs[NUM_SMALL_PRIMES];
static uint64_t prime_maxq[NUM_SMALL_PRIMES];
static uint16_t spf[65536];
static char digit_pairs[200];
static int factor_tables_ready = 0;

static void init_factor_tables(void) {
    if (factor_tables_ready) return;
    for (size_t i = 0; i < NUM_SMALL_PRIMES; i++) {
        uint64_t p = SMALL_PRIMES[i];
        uint64_t inv = p;
        for (int k = 0; k < 6; k++) inv *= (2 - p * inv);
        prime_invs[i] = inv;
        prime_maxq[i] = UINT64_MAX / p;
        prime_invs32[i] = (uint32_t)inv;
        prime_maxq32[i] = (uint32_t)(UINT32_MAX / (uint32_t)p);
    }
    for (uint32_t i = 2; i < 65536; i++) {
        if (spf[i] == 0) {
            spf[i] = (uint16_t)i;
            if (i < 256) {
                for (uint32_t j = i * i; j < 65536; j += i) {
                    if (spf[j] == 0) spf[j] = (uint16_t)i;
                }
            }
        }
    }
    for (int i = 0; i < 100; i++) {
        digit_pairs[i * 2] = (char)('0' + (i / 10));
        digit_pairs[i * 2 + 1] = (char)('0' + (i % 10));
    }
    factor_tables_ready = 1;
}

static inline uint64_t mul_mod64(uint64_t a, uint64_t b, uint64_t m) {
#if defined(__SIZEOF_INT128__)
    return (uint64_t)(((__uint128_t)a * b) % m);
#else
    uint64_t res = 0;
    a %= m;
    while (b > 0) {
        if (b & 1) res = (a >= m - res) ? a - (m - res) : res + a;
        a = (a >= m - a) ? a - (m - a) : a + a;
        b >>= 1;
    }
    return res;
#endif
}

static uint64_t pow_mod64(uint64_t base, uint64_t exp, uint64_t m) {
    uint64_t res = 1;
    base %= m;
    while (exp > 0) {
        if (exp & 1) res = mul_mod64(res, base, m);
        base = mul_mod64(base, base, m);
        exp >>= 1;
    }
    return res;
}

static uint64_t gcd64(uint64_t a, uint64_t b) {
    if (!a) return b;
    if (!b) return a;
    int shift = __builtin_ctzll(a | b);
    a >>= __builtin_ctzll(a);
    do {
        b >>= __builtin_ctzll(b);
        if (a > b) { uint64_t t = a; a = b; b = t; }
        b -= a;
    } while (b != 0);
    return a << shift;
}

static uint64_t pow_mod32(uint64_t base, uint64_t exp, uint64_t m) {
    uint64_t res = 1;
    base %= m;
    while (exp > 0) {
        if (exp & 1) res = (res * base) % m;
        base = (base * base) % m;
        exp >>= 1;
    }
    return res;
}

static int is_prime64(uint64_t n) {
    if (n < 2) return 0;
    if (n == 2 || n == 3 || n == 5 || n == 7) return 1;
    if (!(n & 1)) return 0;
    uint64_t d = n - 1;
    int s = __builtin_ctzll(d);
    d >>= s;

    if (n <= 0xffffffffULL) {
        static const uint64_t bases32[3] = { 2, 7, 61 };
        for (int i = 0; i < 3; i++) {
            uint64_t a = bases32[i] % n;
            if (a == 0) continue;
            uint64_t x = pow_mod32(a, d, n);
            if (x == 1 || x == n - 1) continue;
            int comp = 1;
            for (int r = 1; r < s; r++) {
                x = (x * x) % n;
                if (x == n - 1) { comp = 0; break; }
            }
            if (comp) return 0;
        }
        return 1;
    }

    static const uint64_t bases64[7] = { 2, 325, 9375, 28178, 450775, 9780504, 1795265022 };
    for (size_t i = 0; i < 7; i++) {
        uint64_t a = bases64[i] % n;
        if (a == 0) continue;
        uint64_t x = pow_mod64(a, d, n);
        if (x == 1 || x == n - 1) continue;
        int comp = 1;
        for (int r = 1; r < s; r++) {
            x = mul_mod64(x, x, n);
            if (x == n - 1) { comp = 0; break; }
        }
        if (comp) return 0;
    }
    return 1;
}

static uint64_t pollard_rho64(uint64_t n) {
    if (!(n & 1)) return 2;
    uint64_t c = 1;
    for (;;) {
        uint64_t y = 2, r = 1, q = 1, g = 1, x = 2, ys = 2;
        if (n <= 0xffffffffULL) {
            while (g == 1) {
                x = y;
                for (uint64_t i = 0; i < r; i++) y = (y * y + c) % n;
                uint64_t k = 0;
                while (k < r && g == 1) {
                    ys = y;
                    uint64_t lim = r - k;
                    if (lim > 16) lim = 16;
                    for (uint64_t j = 0; j < lim; j++) {
                        y = (y * y + c) % n;
                        uint64_t diff = x > y ? x - y : y - x;
                        q = (q * diff) % n;
                    }
                    g = gcd64(q, n);
                    k += lim;
                }
                r <<= 1;
            }
            if (g == n) {
                do {
                    ys = (ys * ys + c) % n;
                    uint64_t diff = x > ys ? x - ys : ys - x;
                    g = gcd64(diff, n);
                } while (g == 1);
            }
        } else {
            while (g == 1) {
                x = y;
                for (uint64_t i = 0; i < r; i++) {
                    y = mul_mod64(y, y, n) + c;
                    if (y >= n) y -= n;
                }
                uint64_t k = 0;
                while (k < r && g == 1) {
                    ys = y;
                    uint64_t lim = r - k;
                    if (lim > 64) lim = 64;
                    for (uint64_t j = 0; j < lim; j++) {
                        y = mul_mod64(y, y, n) + c;
                        if (y >= n) y -= n;
                        uint64_t diff = x > y ? x - y : y - x;
                        q = mul_mod64(q, diff, n);
                    }
                    g = gcd64(q, n);
                    k += lim;
                }
                r <<= 1;
            }
            if (g == n) {
                do {
                    ys = mul_mod64(ys, ys, n) + c;
                    if (ys >= n) ys -= n;
                    uint64_t diff = x > ys ? x - ys : ys - x;
                    g = gcd64(diff, n);
                } while (g == 1);
            }
        }
        if (g != n) return g;
        c++;
    }
}

static void factor_rec64(uint64_t n, uint64_t *out, int *cnt) {
    if (n <= 1) return;
    if (n < 65536ULL) {
        while (n > 1) {
            uint16_t f = spf[n];
            out[(*cnt)++] = f;
            n /= f;
        }
        return;
    }
    if (n < 1009ULL * 1009ULL || is_prime64(n)) {
        out[(*cnt)++] = n;
        return;
    }
    uint64_t d = pollard_rho64(n);
    factor_rec64(d, out, cnt);
    factor_rec64(n / d, out, cnt);
}

static inline size_t fmt_u64(unsigned char *dst, uint64_t v) {
    char tmp[24];
    int len = 0;
    while (v >= 100) {
        uint64_t q = v / 100;
        uint64_t r = (v - q * 100) * 2;
        tmp[len++] = digit_pairs[r + 1];
        tmp[len++] = digit_pairs[r];
        v = q;
    }
    if (v >= 10) {
        uint64_t r = v * 2;
        tmp[len++] = digit_pairs[r + 1];
        tmp[len++] = digit_pairs[r];
    } else {
        tmp[len++] = (char)('0' + v);
    }
    for (int i = 0; i < len; i++) {
        dst[i] = (unsigned char)tmp[len - 1 - i];
    }
    return (size_t)len;
}

static int write_all_fac(int fd, const unsigned char *buf, size_t len) {
    size_t off = 0;
    while (off < len) {
        ssize_t w = write(fd, buf + off, len - off);
        if (w < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        off += (size_t)w;
    }
    return 0;
}

static int fac_out_fd = 1;
static unsigned char *fac_buf = NULL;
static size_t fac_len = 0;
static const size_t FAC_CAP = 262144;

int prismio_factor_flush(void) {
    if (!fac_buf || fac_len == 0) return 0;
    int rc = write_all_fac(fac_out_fd, fac_buf, fac_len);
    fac_len = 0;
    return rc;
}

/* Factors a 64-bit unsigned integer and appends formatted line to internal buffer.
 * Returns 0 on success, -1 on write error. */
int prismio_factor_u64_emit(uint64_t n, int exponents) {
    init_factor_tables();
    if (!fac_buf) {
        fac_buf = (unsigned char *)malloc(FAC_CAP);
        if (!fac_buf) return -1;
    }
    if (fac_len + 512 > FAC_CAP) {
        if (prismio_factor_flush() != 0) return -1;
    }

    uint64_t factors[64];
    int cnt = 0;
    uint64_t rem = n;
    if (rem > 1) {
        int tz = __builtin_ctzll(rem);
        for (int i = 0; i < tz; i++) factors[cnt++] = 2;
        rem >>= tz;
        if (rem <= 0xffffffffULL) {
            uint32_t r32 = (uint32_t)rem;
            for (size_t i = 0; i < NUM_SMALL_PRIMES; i++) {
                uint32_t inv = prime_invs32[i];
                uint32_t maxq = prime_maxq32[i];
                uint32_t q = r32 * inv;
                if (q <= maxq) {
                    uint32_t p = SMALL_PRIMES[i];
                    do {
                        factors[cnt++] = p;
                        r32 = q;
                        q = r32 * inv;
                    } while (q <= maxq);
                    if (r32 < 65536U) break;
                }
            }
            if (r32 < 65536U) {
                while (r32 > 1) {
                    uint16_t f = spf[r32];
                    factors[cnt++] = f;
                    r32 /= f;
                }
                rem = 1;
            } else {
                rem = r32;
            }
        } else {
            for (size_t i = 0; i < NUM_SMALL_PRIMES; i++) {
                uint64_t p = SMALL_PRIMES[i];
                if (p * p > rem) break;
                uint64_t inv = prime_invs[i];
                uint64_t maxq = prime_maxq[i];
                for (;;) {
                    uint64_t q = rem * inv;
                    if (q > maxq) break;
                    factors[cnt++] = p;
                    rem = q;
                }
            }
        }
        if (rem > 1) {
            if (rem < 1009ULL * 1009ULL) {
                factors[cnt++] = rem;
            } else {
                factor_rec64(rem, factors, &cnt);
            }
        }
    }

    /* Insertion sort ascending */
    for (int i = 1; i < cnt; i++) {
        uint64_t key = factors[i];
        int j = i - 1;
        while (j >= 0 && factors[j] > key) {
            factors[j + 1] = factors[j];
            j--;
        }
        factors[j + 1] = key;
    }

    unsigned char *d = fac_buf + fac_len;
    size_t pos = fmt_u64(d, n);
    d[pos++] = ':';
    if (exponents) {
        int k = 0;
        while (k < cnt) {
            uint64_t f = factors[k];
            int e = 1;
            while (k + e < cnt && factors[k + e] == f) e++;
            d[pos++] = ' ';
            pos += fmt_u64(d + pos, f);
            if (e > 1) {
                d[pos++] = '^';
                pos += fmt_u64(d + pos, (uint64_t)e);
            }
            k += e;
        }
    } else {
        for (int k = 0; k < cnt; k++) {
            d[pos++] = ' ';
            pos += fmt_u64(d + pos, factors[k]);
        }
    }
    d[pos++] = '\n';
    fac_len += pos;
    return 0;
}

/* Parses an ASCII unsigned 64-bit integer and emits its factorization.
 * Returns: 0 = ok, 1 = not a valid uint64 (caller should fall back to BigInt), -1 = write error. */
int prismio_factor_str_emit(const char *s, int len, int exponents) {
    int i = 0;
    while (i < len && (s[i] == ' ' || s[i] == '\t' || s[i] == '\n')) i++;
    if (i < len && s[i] == '+') i++;
    if (i >= len) return 1;
    uint64_t val = 0;
    const uint64_t limit = UINT64_MAX;
    while (i < len) {
        unsigned char c = (unsigned char)s[i];
        if (c < '0' || c > '9') return 1;
        uint64_t d = (uint64_t)(c - '0');
        if (val > (limit - d) / 10ULL) return 1;
        val = val * 10ULL + d;
        i++;
    }
    return prismio_factor_u64_emit(val, exponents);
}

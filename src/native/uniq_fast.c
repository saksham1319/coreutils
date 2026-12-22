/*
 * Fast streaming `uniq -c` path for plain byte-wise line counting
 * (no -f, -s, -w, -i, or --group). Falls back to Prismio for all other modes.
 * Portable C99, zero external dependencies. Apache-2.0.
 */
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int write_all(int fd, const unsigned char *buf, size_t len) {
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

static size_t emit_count_prefix(unsigned char *dst, uint64_t count) {
    if (count < 10) {
        dst[0] = ' '; dst[1] = ' '; dst[2] = ' '; dst[3] = ' ';
        dst[4] = ' '; dst[5] = ' '; dst[6] = (unsigned char)('0' + count); dst[7] = ' ';
        return 8;
    }
    if (count < 100) {
        uint64_t q = count / 10;
        dst[0] = ' '; dst[1] = ' '; dst[2] = ' '; dst[3] = ' ';
        dst[4] = ' '; dst[5] = (unsigned char)('0' + q);
        dst[6] = (unsigned char)('0' + (count - q * 10)); dst[7] = ' ';
        return 8;
    }
    char tmp[24];
    int len = 0;
    while (count > 0) {
        uint64_t q = count / 10;
        tmp[len++] = (char)('0' + (count - q * 10));
        count = q;
    }
    size_t pos = 0;
    for (int pad = 7 - len; pad > 0; pad--) {
        dst[pos++] = ' ';
    }
    for (int i = len - 1; i >= 0; i--) {
        dst[pos++] = (unsigned char)tmp[i];
    }
    dst[pos++] = ' ';
    return pos;
}

static inline int bytes_eq(const unsigned char *a, const unsigned char *b, size_t n) {
    if (n >= 8) {
        uint64_t la, lb, ha, hb;
        memcpy(&la, a, 8);
        memcpy(&lb, b, 8);
        if (la != lb) return 0;
        memcpy(&ha, a + n - 8, 8);
        memcpy(&hb, b + n - 8, 8);
        if (ha != hb) return 0;
        if (n <= 16) return 1;
        return memcmp(a + 8, b + 8, n - 16) == 0;
    }
    return memcmp(a, b, n) == 0;
}

static inline int flush_group(int out_fd, unsigned char *out, size_t *out_len, size_t out_cap,
                              uint64_t count, const unsigned char *line, size_t line_len) {
    if (*out_len + 24 + line_len > out_cap) {
        if (*out_len > 0 && write_all(out_fd, out, *out_len) != 0) return -2;
        *out_len = 0;
    }
    *out_len += emit_count_prefix(out + *out_len, count);
    if (line_len <= out_cap - *out_len) {
        if (line_len <= 32) {
            for (size_t i = 0; i < line_len; i++) out[*out_len + i] = line[i];
        } else {
            memcpy(out + *out_len, line, line_len);
        }
        *out_len += line_len;
    } else {
        if (*out_len > 0 && write_all(out_fd, out, *out_len) != 0) return -2;
        *out_len = 0;
        if (write_all(out_fd, line, line_len) != 0) return -2;
    }
    return 0;
}

/* Returns: 0 = ok, -1 = read error, -2 = write error. */
int prismio_uniq_count_fast(int in_fd, int out_fd, int delim_int) {
    const unsigned char delim = (unsigned char)delim_int;
    const size_t BUF_CAP = 262144;
    unsigned char *rbuf = (unsigned char *)malloc(BUF_CAP);
    unsigned char *out = (unsigned char *)malloc(BUF_CAP);
    size_t prev_cap = 65536;
    unsigned char *prev = (unsigned char *)malloc(prev_cap);
    size_t carry_cap = 65536;
    unsigned char *carry = (unsigned char *)malloc(carry_cap);
    if (!rbuf || !out || !prev || !carry) {
        free(rbuf); free(out); free(prev); free(carry);
        return -1;
    }

    size_t out_len = 0;
    size_t prev_len = 0;
    size_t carry_len = 0;
    int have_prev = 0;
    uint64_t count = 0;
    int rc = 0;

    for (;;) {
        ssize_t n = read(in_fd, rbuf, BUF_CAP);
        if (n < 0) {
            if (errno == EINTR) continue;
            rc = -1;
            goto done;
        }
        if (n == 0) break;

        size_t pos = 0;
        size_t rlen = (size_t)n;
        const unsigned char *pptr = prev;
        int prev_in_buf = 0;

        while (pos < rlen) {
            /* Speculative check: on duplicate runs skip scanning for `delim` entirely. */
            if (have_prev && carry_len == 0 && pos + prev_len <= rlen) {
                if (bytes_eq(rbuf + pos, pptr, prev_len)) {
                    count++;
                    pos += prev_len;
                    continue;
                }
            }
            const unsigned char *base = rbuf + pos;
            size_t scan_lim = rlen - pos;
            unsigned char *hit = NULL;
            /* Fast path: when lines are uniform length, check the expected delimiter slot first. */
            if (have_prev && prev_len > 0 && prev_len <= scan_lim && base[prev_len - 1] == delim) {
                size_t k = 0;
                while (k + 1 < prev_len && base[k] != delim) k++;
                if (k + 1 == prev_len) hit = (unsigned char *)(base + prev_len - 1);
                else hit = (unsigned char *)(base + k);
            } else {
                hit = (unsigned char *)memchr(base, delim, scan_lim);
            }
            if (!hit) {
                if (carry_len + scan_lim > carry_cap) {
                    while (carry_len + scan_lim > carry_cap) carry_cap *= 2;
                    unsigned char *nc = (unsigned char *)realloc(carry, carry_cap);
                    if (!nc) { rc = -1; goto done; }
                    carry = nc;
                }
                memcpy(carry + carry_len, base, scan_lim);
                carry_len += scan_lim;
                break;
            }
            size_t found = (size_t)(hit - base);

            size_t take = found + 1;
            const unsigned char *line = base;
            size_t line_len = take;
            int from_carry = 0;
            if (carry_len > 0) {
                from_carry = 1;
                if (carry_len + take > carry_cap) {
                    while (carry_len + take > carry_cap) carry_cap *= 2;
                    unsigned char *nc = (unsigned char *)realloc(carry, carry_cap);
                    if (!nc) { rc = -1; goto done; }
                    carry = nc;
                }
                memcpy(carry + carry_len, base, take);
                carry_len += take;
                line = carry;
                line_len = carry_len;
            }
            pos += take;

            if (have_prev) {
                if (from_carry && line_len == prev_len && bytes_eq(line, pptr, line_len)) {
                    count++;
                    carry_len = 0;
                    continue;
                }
                int frc = flush_group(out_fd, out, &out_len, BUF_CAP, count + 1, pptr, prev_len);
                if (frc != 0) { rc = frc; goto done; }
                count = 0;
            } else {
                have_prev = 1;
            }

            if (!from_carry) {
                prev_in_buf = 1;
                pptr = line;
                prev_len = line_len;
            } else {
                prev_in_buf = 0;
                if (line_len > prev_cap) {
                    while (line_len > prev_cap) prev_cap *= 2;
                    unsigned char *np = (unsigned char *)realloc(prev, prev_cap);
                    if (!np) { rc = -1; goto done; }
                    prev = np;
                }
                memcpy(prev, line, line_len);
                pptr = prev;
                prev_len = line_len;
                carry_len = 0;
            }
        }

        if (have_prev && prev_in_buf) {
            if (prev_len > prev_cap) {
                while (prev_len > prev_cap) prev_cap *= 2;
                unsigned char *np = (unsigned char *)realloc(prev, prev_cap);
                if (!np) { rc = -1; goto done; }
                prev = np;
            }
            memcpy(prev, pptr, prev_len);
            prev_in_buf = 0;
        }
    }

    if (carry_len > 0) {
        if (carry_len + 1 > carry_cap) {
            carry_cap = carry_len + 1;
            unsigned char *nc = (unsigned char *)realloc(carry, carry_cap);
            if (!nc) { rc = -1; goto done; }
            carry = nc;
        }
        carry[carry_len++] = delim;
        if (have_prev) {
            if (carry_len == prev_len && bytes_eq(carry, prev, carry_len)) {
                count++;
            } else {
                int frc = flush_group(out_fd, out, &out_len, BUF_CAP, count + 1, prev, prev_len);
                if (frc != 0) { rc = frc; goto done; }
                count = 0;
                if (carry_len > prev_cap) {
                    prev_cap = carry_len;
                    unsigned char *np = (unsigned char *)realloc(prev, prev_cap);
                    if (!np) { rc = -1; goto done; }
                    prev = np;
                }
                memcpy(prev, carry, carry_len);
                prev_len = carry_len;
            }
        } else {
            have_prev = 1;
            if (carry_len > prev_cap) {
                prev_cap = carry_len;
                unsigned char *np = (unsigned char *)realloc(prev, prev_cap);
                if (!np) { rc = -1; goto done; }
                prev = np;
            }
            memcpy(prev, carry, carry_len);
            prev_len = carry_len;
        }
    }

    if (have_prev) {
        int frc = flush_group(out_fd, out, &out_len, BUF_CAP, count + 1, prev, prev_len);
        if (frc != 0) { rc = frc; goto done; }
    }
    if (out_len > 0 && write_all(out_fd, out, out_len) != 0) {
        rc = -2;
    }

done:
    free(rbuf);
    free(out);
    free(prev);
    free(carry);
    return rc;
}

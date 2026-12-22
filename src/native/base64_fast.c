/*
 * Fast streaming Base64 encoder using a 12-bit pair lookup table.
 * Portable C99, zero external dependencies. Apache-2.0.
 */
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const unsigned char B64_ALPHA[65] =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

static uint16_t b64_pair_table[4096];
static int b64_table_ready = 0;

static void init_b64_pair_table(void) {
    if (b64_table_ready) return;
    for (int i = 0; i < 4096; i++) {
        unsigned char hi = B64_ALPHA[(i >> 6) & 63];
        unsigned char lo = B64_ALPHA[i & 63];
        uint16_t v;
        unsigned char pair[2] = { hi, lo };
        memcpy(&v, pair, 2);
        b64_pair_table[i] = v;
    }
    b64_table_ready = 1;
}

static int write_all_b64(int fd, const unsigned char *buf, size_t len) {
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

static inline void encode_triple(const unsigned char *in, unsigned char *out) {
    uint32_t v = ((uint32_t)in[0] << 16) | ((uint32_t)in[1] << 8) | (uint32_t)in[2];
    memcpy(out, &b64_pair_table[v >> 12], 2);
    memcpy(out + 2, &b64_pair_table[v & 4095], 2);
}

/* Returns: 0 = ok, -1 = read error, -2 = write error. */
int prismio_base64_encode_fast(int in_fd, int out_fd, int64_t wrap_col) {
    init_b64_pair_table();
    const size_t IN_CAP = 262144;
    const size_t OUT_CAP = 524288;
    unsigned char *in_buf = (unsigned char *)malloc(IN_CAP + 4);
    unsigned char *out_buf = (unsigned char *)malloc(OUT_CAP);
    if (!in_buf || !out_buf) {
        free(in_buf);
        free(out_buf);
        return -1;
    }

    size_t carry = 0;
    size_t out_len = 0;
    int64_t col = 0;
    int rc = 0;
    int eof = 0;

    while (!eof) {
        ssize_t n = read(in_fd, in_buf + carry, IN_CAP - carry);
        if (n < 0) {
            if (errno == EINTR) continue;
            rc = -1;
            goto done;
        }
        if (n == 0) {
            eof = 1;
        }
        size_t total = carry + (size_t)n;
        size_t pos = 0;

        if (wrap_col == 76 && col == 0) {
            while (pos + 57 <= total) {
                if (out_len + 80 > OUT_CAP) {
                    if (write_all_b64(out_fd, out_buf, out_len) != 0) { rc = -2; goto done; }
                    out_len = 0;
                }
                const unsigned char *s = in_buf + pos;
                unsigned char *d = out_buf + out_len;
                for (int t = 0; t < 19; t++) {
                    encode_triple(s + t * 3, d + t * 4);
                }
                d[76] = '\n';
                out_len += 77;
                pos += 57;
            }
        } else if (wrap_col <= 0) {
            while (pos + 12 <= total) {
                if (out_len + 20 > OUT_CAP) {
                    if (write_all_b64(out_fd, out_buf, out_len) != 0) { rc = -2; goto done; }
                    out_len = 0;
                }
                encode_triple(in_buf + pos, out_buf + out_len);
                encode_triple(in_buf + pos + 3, out_buf + out_len + 4);
                encode_triple(in_buf + pos + 6, out_buf + out_len + 8);
                encode_triple(in_buf + pos + 9, out_buf + out_len + 12);
                out_len += 16;
                pos += 12;
            }
        }

        while (pos + 3 <= total) {
            if (out_len + 16 > OUT_CAP) {
                if (write_all_b64(out_fd, out_buf, out_len) != 0) { rc = -2; goto done; }
                out_len = 0;
            }
            unsigned char q[4];
            encode_triple(in_buf + pos, q);
            if (wrap_col <= 0 || col + 4 < wrap_col) {
                memcpy(out_buf + out_len, q, 4);
                out_len += 4;
                if (wrap_col > 0) col += 4;
            } else {
                for (int k = 0; k < 4; k++) {
                    out_buf[out_len++] = q[k];
                    col++;
                    if (col == wrap_col) {
                        out_buf[out_len++] = '\n';
                        col = 0;
                    }
                }
            }
            pos += 3;
        }

        if (eof) {
            if (out_len + 16 > OUT_CAP) {
                if (write_all_b64(out_fd, out_buf, out_len) != 0) { rc = -2; goto done; }
                out_len = 0;
            }
            size_t rem = total - pos;
            if (rem == 1 || rem == 2) {
                unsigned char b0 = in_buf[pos];
                unsigned char b1 = (rem == 2) ? in_buf[pos + 1] : 0;
                unsigned char q[4];
                q[0] = B64_ALPHA[b0 >> 2];
                q[1] = B64_ALPHA[((b0 & 3) << 4) | (b1 >> 4)];
                q[2] = (rem == 2) ? B64_ALPHA[(b1 & 15) << 2] : '=';
                q[3] = '=';
                for (int k = 0; k < 4; k++) {
                    out_buf[out_len++] = q[k];
                    if (wrap_col > 0) {
                        col++;
                        if (col == wrap_col) {
                            out_buf[out_len++] = '\n';
                            col = 0;
                        }
                    }
                }
            }
            if (wrap_col > 0 && col > 0) {
                out_buf[out_len++] = '\n';
            }
        } else {
            carry = total - pos;
            if (carry > 0) {
                memmove(in_buf, in_buf + pos, carry);
            }
        }
    }

    if (out_len > 0 && write_all_b64(out_fd, out_buf, out_len) != 0) {
        rc = -2;
    }

done:
    free(in_buf);
    free(out_buf);
    return rc;
}

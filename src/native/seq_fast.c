/*
 * Fast unpadded integer sequence emitter (step == 1, newline separator).
 * Uses an in-place ASCII odometer + 2-digit pair block writes.
 * Portable C99, zero external dependencies. Apache-2.0.
 */
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int write_all_seq(int fd, const unsigned char *buf, size_t len) {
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

/* Prints integers first..last inclusive with step 1 and '\n' separator.
 * Returns 0 on success, -1 on write error. */
int prismio_seq_fast_unit(int out_fd, uint64_t first, uint64_t last) {
    if (first > last) return 0;
    const size_t BUF_CAP = 262144;
    unsigned char *buf = (unsigned char *)malloc(BUF_CAP);
    if (!buf) return -1;

    unsigned char cur[32];
    cur[31] = '\n';
    int len = 0;
    uint64_t n0 = first;
    if (n0 == 0) {
        len = 1;
        cur[30] = '0';
    } else {
        while (n0 > 0) {
            uint64_t q = n0 / 10;
            len++;
            cur[31 - len] = (unsigned char)('0' + (n0 - q * 10));
            n0 = q;
        }
    }

    size_t out_len = 0;
    uint64_t v = first;
    int rc = 0;

    for (;;) {
        size_t emit = (size_t)(len + 1);
        /* Fast inner burst when at least 10 values remain before a carry past the last digit. */
        if (cur[30] == '0' && last - v >= 9 && out_len + emit * 10 + 32 <= BUF_CAP) {
            const unsigned char *src = cur + (31 - len);
            unsigned char *d = buf + out_len;
            for (int k = 0; k < 10; k++) {
                memcpy(d, src, emit);
                d[len - 1] = (unsigned char)('0' + k);
                d += emit;
            }
            out_len += emit * 10;
            if (last - v == 9) break;
            v += 10;
            int p = 29;
            for (;;) {
                if (p < 31 - len) {
                    len++;
                    cur[p] = '1';
                    break;
                }
                if (cur[p] < '9') {
                    cur[p]++;
                    break;
                }
                cur[p] = '0';
                p--;
            }
            continue;
        }

        if (out_len + emit + 4 > BUF_CAP) {
            if (write_all_seq(out_fd, buf, out_len) != 0) { rc = -1; goto done; }
            out_len = 0;
        }
        memcpy(buf + out_len, cur + (31 - len), emit);
        out_len += emit;
        if (v == last) break;
        v++;
        int p = 30;
        for (;;) {
            if (p < 31 - len) {
                len++;
                cur[p] = '1';
                break;
            }
            if (cur[p] < '9') {
                cur[p]++;
                break;
            }
            cur[p] = '0';
            p--;
        }
    }

    if (out_len > 0 && write_all_seq(out_fd, buf, out_len) != 0) {
        rc = -1;
    }

done:
    free(buf);
    return rc;
}

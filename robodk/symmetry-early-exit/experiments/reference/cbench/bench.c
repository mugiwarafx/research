/* Pilot microbenchmark: what does the symmetry check cost, and what does it skip, in compiled code?
 *
 * Output variable: 5 symmetric triangular terms on [0, 100] (all certified, axes on the sample grid).
 * Methods:  sampled-eval   evaluate the active terms at n nodes, clip, max, sum(y*mu)/sum(mu)
 *           sampled-table  same, but output terms are pre-sampled at design time (embedded style)
 *           exact          closed-form centroid of the upper envelope (no sampling)
 *           check          the certificate alone: one pass over the term activations
 * Case classes: 1 active term (eligible), 2 or 3 adjacent active terms (not eligible).
 * Also: a 2-input, 25-rule fuzzify + rule stage, to see what share of an inference is defuzzification.
 *
 * Build: cc -O2 -o bench bench.c -lm      Run: ./bench [--verify]   (pin it with taskset -c 1 on Linux)
 */
#if !defined(__APPLE__)
#define _POSIX_C_SOURCE 199309L   /* clock_gettime on glibc; macOS exposes it by default */
#endif
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define T 5          /* output terms */
#define NMAX 1001
#define CASES 2000
#define ROUNDS 11

typedef struct { double a, b, c, d; } trap_t;

static const trap_t OUT[T] = {
    {0, 15, 15, 30}, {17.5, 32.5, 32.5, 47.5}, {35, 50, 50, 65}, {52.5, 67.5, 67.5, 82.5}, {70, 85, 85, 100}};
static const double LO = 0.0, HI = 100.0;
static double AXIS[T];                 /* design-time: certified axis per term, NaN if none */
static double TABLE[T][NMAX], GRID[NMAX];

static inline double trap_mu(const trap_t *t, double y) {
    if (y <= t->a || y >= t->d) return 0.0;
    if (y < t->b) return (y - t->a) / (t->b - t->a);
    if (y <= t->c) return 1.0;
    return (t->d - y) / (t->d - t->c);
}

__attribute__((noinline)) int shared_axis(const double *alpha, double *c) {
    int seen = 0;
    double c0 = 0.0;
    for (int j = 0; j < T; j++) {
        if (!(alpha[j] > 0.0)) continue;
        double ax = AXIS[j];
        if (ax != ax) return 0;                 /* NaN: term not certified */
        if (!seen) { c0 = ax; seen = 1; }
        else if (ax != c0) return 0;
    }
    *c = c0;
    return seen;
}

__attribute__((noinline)) double centroid_sampled(const double *alpha, int n) {
    int act[T], k = 0;
    for (int j = 0; j < T; j++) if (alpha[j] > 0.0) act[k++] = j;
    double h = (HI - LO) / (n - 1), num = 0.0, den = 0.0;
    for (int i = 0; i < n; i++) {
        double y = LO + i * h, mu = 0.0;
        for (int q = 0; q < k; q++) {
            double m = trap_mu(&OUT[act[q]], y);
            if (m > alpha[act[q]]) m = alpha[act[q]];
            if (m > mu) mu = m;
        }
        num += y * mu;
        den += mu;
    }
    return den > 0.0 ? num / den : NAN;
}

__attribute__((noinline)) double centroid_table(const double *alpha, int n) {
    double mu[NMAX];
    memset(mu, 0, sizeof(double) * (size_t)n);
    for (int j = 0; j < T; j++) {
        double al = alpha[j];
        if (!(al > 0.0)) continue;
        const double *row = TABLE[j];
        for (int i = 0; i < n; i++) {
            double m = row[i] < al ? row[i] : al;
            mu[i] = mu[i] > m ? mu[i] : m;
        }
    }
    double num = 0.0, den = 0.0;
    for (int i = 0; i < n; i++) { num += GRID[i] * mu[i]; den += mu[i]; }
    return den > 0.0 ? num / den : NAN;
}

__attribute__((noinline)) double centroid_exact(const double *alpha) {
    int act[T], k = 0;
    double p1[T], p2[T], xs[4 * T];
    int nx = 0;
    for (int j = 0; j < T; j++) {
        if (!(alpha[j] > 0.0)) continue;
        const trap_t *t = &OUT[j];
        p1[k] = t->a + alpha[j] * (t->b - t->a);
        p2[k] = t->d - alpha[j] * (t->d - t->c);
        xs[nx++] = t->a; xs[nx++] = p1[k]; xs[nx++] = p2[k]; xs[nx++] = t->d;
        act[k++] = j;
    }
    if (k == 0) return NAN;
    for (int i = 1; i < nx; i++) {              /* insertion sort, nx <= 20 */
        double v = xs[i]; int j = i - 1;
        while (j >= 0 && xs[j] > v) { xs[j + 1] = xs[j]; j--; }
        xs[j + 1] = v;
    }
    double area = 0.0, moment = 0.0;
    for (int i = 0; i + 1 < nx; i++) {
        double x0 = xs[i], x1 = xs[i + 1];
        if (!(x1 > x0)) continue;
        double xm = 0.5 * (x0 + x1), v0[T], s[T];
        for (int q = 0; q < k; q++) {
            const trap_t *t = &OUT[act[q]];
            if (xm <= t->a || xm >= t->d) { v0[q] = 0.0; s[q] = 0.0; }
            else if (xm < p1[q]) { s[q] = 1.0 / (t->b - t->a); v0[q] = (x0 - t->a) * s[q]; }
            else if (xm <= p2[q]) { s[q] = 0.0; v0[q] = alpha[act[q]]; }
            else { s[q] = -1.0 / (t->d - t->c); v0[q] = (t->d - x0) / (t->d - t->c); }
        }
        int cur = 0;
        for (int q = 1; q < k; q++)
            if (v0[q] > v0[cur] || (v0[q] == v0[cur] && s[q] > s[cur])) cur = q;
        double x = x0;
        for (;;) {
            double vc = v0[cur] + s[cur] * (x - x0), xn = x1;
            int nxt = -1;
            for (int q = 0; q < k; q++) {
                if (!(s[q] > s[cur])) continue;
                double xc = x + (vc - (v0[q] + s[q] * (x - x0))) / (s[q] - s[cur]);
                if (xc < xn) { xn = xc; nxt = q; }
            }
            if (xn < x) xn = x;
            double m1 = v0[cur] + s[cur] * (xn - x0), w = xn - x;
            area += w * (vc + m1) * 0.5;
            moment += w * (vc * (2.0 * x + xn) + m1 * (x + 2.0 * xn)) / 6.0;
            x = xn;
            if (nxt < 0) break;
            cur = nxt;
        }
    }
    return area > 0.0 ? moment / area : NAN;
}

/* ---- a 2-input, 25-rule front end: 5 triangular terms per input on [-1, 1], PD-like rule table */
__attribute__((noinline)) void fuzzify_and_fire(double e, double de, double *alpha) {
    double me[5], md[5];
    for (int i = 0; i < 5; i++) {
        double peak = -1.0 + 0.5 * i, ue = 1.0 - fabs(e - peak) * 2.0, ud = 1.0 - fabs(de - peak) * 2.0;
        me[i] = ue > 0.0 ? ue : 0.0;
        md[i] = ud > 0.0 ? ud : 0.0;
    }
    for (int j = 0; j < T; j++) alpha[j] = 0.0;
    for (int i = 0; i < 5; i++)
        for (int j = 0; j < 5; j++) {
            double w = me[i] < md[j] ? me[i] : md[j];
            int out = i + j - 2;
            out = out < 0 ? 0 : (out > 4 ? 4 : out);
            if (w > alpha[out]) alpha[out] = w;
        }
}

/* ---- harness */
static uint64_t rng_state = 20261118ULL;
static double urand(void) {                      /* splitmix64 -> [0,1) */
    uint64_t z = (rng_state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z ^= z >> 31;
    return (double)(z >> 11) / 9007199254740992.0;
}
static double now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1e9 + ts.tv_nsec;
}
static int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static double CASE[3][CASES][T];                 /* [class][case][term activation] */
static volatile double sink;

typedef double (*method_fn)(const double *alpha);
static double m_sampled101(const double *al) { return centroid_sampled(al, 101); }
static double m_table101(const double *al) { return centroid_table(al, 101); }
static double m_table1001(const double *al) { return centroid_table(al, 1001); }
static double m_exact(const double *al) { return centroid_exact(al); }
static double m_check(const double *al) { double c = -1.0; return shared_axis(al, &c) ? c : -1.0; }
static double m_check_then_table101(const double *al) { double c; return shared_axis(al, &c) ? c : centroid_table(al, 101); }
static double m_check_then_exact(const double *al) { double c; return shared_axis(al, &c) ? c : centroid_exact(al); }

static double time_method(method_fn f, int cls, int reps) {
    double samples[ROUNDS];
    for (int r = -1; r < ROUNDS; r++) {          /* r = -1 is a warm-up round */
        double acc = 0.0, t0 = now_ns();
        for (int rep = 0; rep < reps; rep++)
            for (int i = 0; i < CASES; i++) acc += f(CASE[cls][i]);
        double dt = now_ns() - t0;
        sink = acc;
        if (r >= 0) samples[r] = dt / ((double)reps * CASES);
    }
    qsort(samples, ROUNDS, sizeof(double), cmp_double);
    return samples[ROUNDS / 2];
}

int main(int argc, char **argv) {
    for (int j = 0; j < T; j++) {
        double m0 = 0.5 * (OUT[j].a + OUT[j].d), m1 = 0.5 * (OUT[j].b + OUT[j].c);
        AXIS[j] = (fabs(m0 - m1) <= 1e-9 * (HI - LO) && OUT[j].a >= LO && OUT[j].d <= HI) ? m1 : NAN;
    }
    for (int i = 0; i < NMAX; i++) GRID[i] = 0.0;
    for (int cls = 0; cls < 3; cls++)
        for (int i = 0; i < CASES; i++) {
            int width = cls + 1, first = (int)(urand() * (T - width + 1));
            for (int j = 0; j < T; j++)
                CASE[cls][i][j] = (j >= first && j < first + width) ? 0.05 + 0.95 * urand() : 0.0;
        }

    if (argc > 1 && strcmp(argv[1], "--verify") == 0) {   /* dump cases and values for cross-checking */
        for (int n = 101; n <= 1001; n += 900) {
            for (int i = 0; i < n; i++) { GRID[i] = LO + i * (HI - LO) / (n - 1); for (int j = 0; j < T; j++) TABLE[j][i] = trap_mu(&OUT[j], GRID[i]); }
            for (int cls = 0; cls < 3; cls++)
                for (int i = 0; i < 200; i++) {
                    const double *al = CASE[cls][i];
                    double c = NAN; int ok = shared_axis(al, &c);
                    printf("%d %d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n", n, cls, ok, al[0], al[1], al[2], al[3], al[4],
                           ok ? c : NAN, centroid_sampled(al, n), centroid_table(al, n), centroid_exact(al));
                }
        }
        return 0;
    }

    static const char *cls_name[3] = {"1 active term (eligible)", "2 active terms", "3 active terms"};
    struct { const char *name; method_fn f; int n; int reps; } M[] = {
        {"sampled-eval n=101", m_sampled101, 101, 20},  {"sampled-table n=101", m_table101, 101, 40},
        {"sampled-table n=1001", m_table1001, 1001, 6}, {"exact (closed form)", m_exact, 0, 60},
        {"check only", m_check, 0, 400},                {"check + sampled-table n=101", m_check_then_table101, 101, 60},
        {"check + exact", m_check_then_exact, 0, 100},
    };
    printf("%-30s", "ns per defuzzification");
    for (int cls = 0; cls < 3; cls++) printf(" %26s", cls_name[cls]);
    printf("\n");
    for (size_t m = 0; m < sizeof M / sizeof M[0]; m++) {
        int n = M[m].n ? M[m].n : 101;
        for (int i = 0; i < n; i++) { GRID[i] = LO + i * (HI - LO) / (n - 1); for (int j = 0; j < T; j++) TABLE[j][i] = trap_mu(&OUT[j], GRID[i]); }
        printf("%-30s", M[m].name);
        for (int cls = 0; cls < 3; cls++) printf(" %26.1f", time_method(M[m].f, cls, M[m].reps));
        printf("\n");
    }

    /* share of a whole inference: fuzzify + 25 rules, then defuzzify */
    enum { NIN = 4000 };
    static double in[NIN][2];
    for (int i = 0; i < NIN; i++) { in[i][0] = -1.0 + 2.0 * urand(); in[i][1] = -1.0 + 2.0 * urand(); }
    for (int i = 0; i < 101; i++) { GRID[i] = LO + i * (HI - LO) / 100; for (int j = 0; j < T; j++) TABLE[j][i] = trap_mu(&OUT[j], GRID[i]); }
    double t_front[ROUNDS], t_full[ROUNDS], t_fast[ROUNDS];
    int eligible = 0;
    for (int r = -1; r < ROUNDS; r++) {
        double alpha[T], acc = 0.0, t0 = now_ns();
        for (int rep = 0; rep < 40; rep++) for (int i = 0; i < NIN; i++) { fuzzify_and_fire(in[i][0], in[i][1], alpha); acc += alpha[2]; }
        double t1 = now_ns();
        for (int rep = 0; rep < 40; rep++) for (int i = 0; i < NIN; i++) { fuzzify_and_fire(in[i][0], in[i][1], alpha); acc += centroid_table(alpha, 101); }
        double t2 = now_ns();
        for (int rep = 0; rep < 40; rep++) for (int i = 0; i < NIN; i++) { fuzzify_and_fire(in[i][0], in[i][1], alpha); double c; acc += shared_axis(alpha, &c) ? c : centroid_table(alpha, 101); }
        double t3 = now_ns();
        sink = acc;
        if (r >= 0) { t_front[r] = (t1 - t0) / (40.0 * NIN); t_full[r] = (t2 - t1) / (40.0 * NIN); t_fast[r] = (t3 - t2) / (40.0 * NIN); }
    }
    for (int i = 0; i < NIN; i++) { double alpha[T], c; fuzzify_and_fire(in[i][0], in[i][1], alpha); eligible += shared_axis(alpha, &c); }
    qsort(t_front, ROUNDS, sizeof(double), cmp_double); qsort(t_full, ROUNDS, sizeof(double), cmp_double); qsort(t_fast, ROUNDS, sizeof(double), cmp_double);
    double front = t_front[ROUNDS / 2], full = t_full[ROUNDS / 2], fast = t_fast[ROUNDS / 2];
    printf("\n2-input, 25-rule inference, uniform inputs, sampled-table n=101 (synthetic rule base)\n");
    printf("  fuzzify + rules only        %8.1f ns\n", front);
    printf("  full inference              %8.1f ns   (defuzzification share %.0f%%)\n", full, 100.0 * (full - front) / full);
    printf("  full inference + early exit %8.1f ns   (eligible inputs %.1f%%, predicted by cost model %.1f ns)\n", fast, 100.0 * eligible / NIN,
           front + (1.0 - (double)eligible / NIN) * (full - front));
    return 0;
}

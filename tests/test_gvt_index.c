/* Test de la recherche d'index GVT1 (mode fichier, sans index en RAM) sur un index de la taille
 * de la carte nationale : exactitude, cout en lectures SD, tuile absente, entrees corrompues.
 * Aucun fichier n'est necessaire : l'index est genere en memoire.
 * Usage : test_gvt_index */
#include "gvt.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define N_TILES 1065454u      /* nombre de tuiles de france.gvt */
#define TILE_BYTES 100u
#define Y_PER_X 3000u
#define MAX_READS_PER_SEARCH 20u

static int fails;
#define CHECK(cond, ...) do { if (!(cond)) { printf("  ECHEC : "); printf(__VA_ARGS__); printf("\n"); fails++; } } while (0)

static uint8_t *index_data;
static uint8_t header[GVT_HEADER_SIZE];
static uint32_t file_size;
static unsigned reads;

static void put32(uint8_t *p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (8 * i)); }
static void put64(uint8_t *p, uint64_t v) { for (int i = 0; i < 8; i++) p[i] = (uint8_t)(v >> (8 * i)); }

static int read_mem(void *ctx, uint32_t off, void *dst, uint32_t len)
{
    (void)ctx;
    reads++;
    if (off < GVT_HEADER_SIZE) {
        if ((uint64_t)off + len > GVT_HEADER_SIZE) return -1;
        memcpy(dst, header + off, len);
        return 0;
    }
    uint64_t io = (uint64_t)off - GVT_HEADER_SIZE;
    if (io + len > (uint64_t)N_TILES * GVT_ENTRY_SIZE) return -1;
    memcpy(dst, index_data + io, len);
    return 0;
}

static uint64_t key_of_i(uint32_t i)
{
    return GVT_KEY(15, i / Y_PER_X, i % Y_PER_X);
}

static void build(void)
{
    uint32_t index_end = GVT_HEADER_SIZE + N_TILES * GVT_ENTRY_SIZE;
    index_data = malloc((size_t)N_TILES * GVT_ENTRY_SIZE);
    if (!index_data) { printf("  ECHEC : allocation\n"); exit(1); }
    for (uint32_t i = 0; i < N_TILES; i++) {
        uint8_t *p = index_data + (size_t)i * GVT_ENTRY_SIZE;
        put64(p, key_of_i(i));
        put32(p + 8, index_end + i * TILE_BYTES);
        put32(p + 12, TILE_BYTES);
    }
    file_size = index_end + N_TILES * TILE_BYTES;
    memset(header, 0, sizeof header);
    memcpy(header, "GVT1", 4);
    header[4] = 2;                         /* version */
    header[6] = 0x00; header[7] = 0x10;    /* 4096, comme les fichiers produits */
    header[8] = 11;                        /* zoom min */
    header[9] = 15;                        /* zoom max */
    put32(header + 12, N_TILES);
    put32(header + 16, GVT_HEADER_SIZE);
}

static int find(gvt_t *g, uint32_t i, gvt_entry_t *e)
{
    return gvt_find_entry(g, 15, i / Y_PER_X, i % Y_PER_X, e);
}

int main(void)
{
    gvt_t g;
    gvt_entry_t e;
    unsigned max_reads = 0;
    uint32_t seed = 12345u;

    build();
    CHECK(gvt_open(&g, read_mem, NULL, file_size) == 0, "ouverture de l'index synthetique");
    if (fails) return 1;

    /* Exactitude et cout : bornes, puis recherches pseudo-aleatoires. */
    {
        uint32_t probes[2] = { 0, N_TILES - 1 };
        for (int k = 0; k < 2; k++) {
            CHECK(find(&g, probes[k], &e) == 1, "entree de bord %u introuvable", probes[k]);
            CHECK(e.offset == GVT_HEADER_SIZE + N_TILES * GVT_ENTRY_SIZE + probes[k] * TILE_BYTES,
                  "offset faux pour l'entree de bord %u", probes[k]);
        }
    }
    for (int k = 0; k < 300; k++) {
        uint32_t i;
        seed = seed * 1664525u + 1013904223u;
        i = (seed >> 8) % N_TILES;
        reads = 0;
        CHECK(find(&g, i, &e) == 1, "entree %u introuvable", i);
        CHECK(e.offset == GVT_HEADER_SIZE + N_TILES * GVT_ENTRY_SIZE + i * TILE_BYTES && e.size == TILE_BYTES,
              "entree %u : offset ou taille faux", i);
        if (reads > max_reads) max_reads = reads;
    }
    printf("  cout maximal d'une recherche : %u lectures (limite %u)\n", max_reads, MAX_READS_PER_SEARCH);
    CHECK(max_reads <= MAX_READS_PER_SEARCH, "trop de lectures par recherche : %u", max_reads);

    /* Tuile absente : entre la derniere tuile de la colonne x=0 et la premiere de x=1. */
    CHECK(gvt_find_entry(&g, 15, 0, Y_PER_X + 500u, &e) == 0, "une tuile absente doit rendre 0");

    /* Entree corrompue : offset dans l'index. Une recherche qui n'atteint pas ce bloc reste valide
     * (la dichotomie part du milieu : on corrompt une entree proche de la fin). */
    {
        uint32_t bad = N_TILES - 5;
        uint8_t *p = index_data + (size_t)bad * GVT_ENTRY_SIZE;
        uint8_t saved[4];
        gvt_t h;
        memcpy(saved, p + 8, 4);
        put32(p + 8, 0);
        CHECK(gvt_open(&h, read_mem, NULL, file_size) == 0, "reouverture");
        CHECK(find(&h, bad, &e) == -1, "une entree dont l'offset est dans l'index doit etre refusee");
        CHECK(find(&h, 10, &e) == 1, "une recherche qui evite le bloc corrompu doit reussir");
        memcpy(p + 8, saved, 4);
    }

    /* Ordre rompu a l'interieur d'un bloc : refuse. */
    {
        uint32_t a = N_TILES / 3;
        uint8_t tmp[8];
        uint8_t *pa = index_data + (size_t)a * GVT_ENTRY_SIZE;
        uint8_t *pb = index_data + (size_t)(a + 1) * GVT_ENTRY_SIZE;
        gvt_t h;
        memcpy(tmp, pa, 8); memcpy(pa, pb, 8); memcpy(pb, tmp, 8);
        CHECK(gvt_open(&h, read_mem, NULL, file_size) == 0, "reouverture");
        CHECK(find(&h, a, &e) == -1, "un bloc dont l'ordre est rompu doit etre refuse");
        memcpy(tmp, pa, 8); memcpy(pa, pb, 8); memcpy(pb, tmp, 8);
    }

    free(index_data);
    if (fails) { printf("%d ECHEC(S)\n", fails); return 1; }
    printf("OK index national synthetique : exactitude, cout en lectures, tuile absente, entrees corrompues\n");
    return 0;
}

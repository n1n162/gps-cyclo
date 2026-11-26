/* Lit un fichier GCR1 produit par tools/route_to_gcr1.py (jeu de tests/make_gcr1_fixture.py, 3 manoeuvres)
 * et verifie chaque champ. Ce test detecte un desaccord de format entre l'ecrivain Python et le lecteur C. */
#include "osm_guidance.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define CHECK(cond) do { if (!(cond)) { \
    fprintf(stderr, "ECHEC ligne %d : %s\n", __LINE__, #cond); return 1; } } while (0)

static int file_read(void *ctx, uint32_t offset, void *dst, uint32_t len)
{
    FILE *f = (FILE *)ctx;
    if (len == 0) return 0;
    if (fseek(f, (long)offset, SEEK_SET) != 0) return -1;
    return fread(dst, 1, len, f) == len ? 0 : -1;
}

int main(int argc, char **argv)
{
    if (argc != 2) { fprintf(stderr, "usage : %s fichier.gcr1\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror(argv[1]); return 2; }

    osm_maneuver_t items[8];
    osm_guidance_t g;
    CHECK(osm_guidance_load(file_read, f, items, 8, &g) == 0);
    CHECK(g.count == 3);

    CHECK(items[0].type == OSM_MANEUVER_RIGHT);
    CHECK(items[0].distance_from_start_m == 1234);
    CHECK(fabsf(items[0].lat - 45.12f) < 1e-4f);
    CHECK(fabsf(items[0].lon - 5.34f) < 1e-4f);
    CHECK(strcmp(items[0].from_name, "Rue de l'Église") == 0);
    CHECK(strcmp(items[0].to_name, "Allée des Tilleuls") == 0);

    CHECK(items[1].type == OSM_MANEUVER_LEFT);
    CHECK(items[1].distance_from_start_m == 2500);
    CHECK(fabsf(items[1].lat - 45.13f) < 1e-4f);
    CHECK(items[1].from_name[0] == '\0');
    CHECK(items[1].to_name[0] == '\0');

    CHECK(items[2].type == OSM_MANEUVER_ARRIVAL);
    CHECK(items[2].distance_from_start_m == 5000);
    CHECK(fabsf(items[2].lon - 5.37f) < 1e-4f);
    CHECK(strlen(items[2].from_name) == 63);
    CHECK(items[2].from_name[0] == 'A' && items[2].from_name[62] == 'A');
    CHECK(strcmp(items[2].to_name, "Place Victor Hugo") == 0);

    osm_maneuver_t next;
    CHECK(osm_guidance_next(&g, 600.0f, 700.0f, &next) == 1);   /* 634 m avant la premiere */
    CHECK(next.type == OSM_MANEUVER_RIGHT);
    CHECK(osm_guidance_next(&g, 300.0f, 700.0f, &next) == 0);   /* 934 m : hors fenetre */
    CHECK(osm_guidance_next(&g, 1235.0f, 700.0f, &next) == 0);  /* premiere depassee, seconde a 1265 m */
    CHECK(osm_guidance_next(&g, 2000.0f, 700.0f, &next) == 1);  /* seconde a 500 m */
    CHECK(next.type == OSM_MANEUVER_LEFT);
    CHECK(osm_guidance_next(&g, 3000.0f, 700.0f, &next) == 0);  /* arrivee a 2000 m */
    CHECK(osm_guidance_next(&g, 4400.0f, 700.0f, &next) == 1);  /* arrivee a 600 m */
    CHECK(next.type == OSM_MANEUVER_ARRIVAL);

    osm_turn_t turn;
    CHECK(osm_guidance_next_turn(&g, 1000.0f, 700.0f, &turn) == 1);
    CHECK(turn.idx == 0 && turn.direction == 1 && turn.angle_deg == 90 && !turn.maneuver);
    CHECK(fabsf(turn.dist_m - 234.0f) < 0.01f);
    CHECK(strcmp(turn.to_name, "Allée des Tilleuls") == 0);
    CHECK(osm_guidance_next_turn(&g, 2000.0f, 700.0f, &turn) == 1);   /* virage a gauche */
    CHECK(turn.idx == 1 && turn.direction == -1 && turn.angle_deg == 90 && turn.to_name[0] == '\0');
    CHECK(osm_guidance_next_turn(&g, 4400.0f, 700.0f, &turn) == 0);   /* l'arrivee ne donne pas de fleche */

    fclose(f);
    printf("test_osm_guidance_file : OK\n");
    return 0;
}

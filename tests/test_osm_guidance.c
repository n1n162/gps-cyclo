#include "osm_guidance.h"
#include <assert.h>
#include <string.h>

static int memory_read(void *ctx, uint32_t offset, void *dst, uint32_t len)
{
    const uint8_t *src = (const uint8_t *)ctx;
    memcpy(dst, src + offset, len);
    return 0;
}

int main(void)
{
    uint8_t buf[128] = {0};
    memcpy(buf, "GCR1", 4);
    buf[4] = 1;
    buf[8] = OSM_MANEUVER_RIGHT;
    buf[9] = 100;

    osm_maneuver_t items[4];
    osm_guidance_t g;
    assert(osm_guidance_load(memory_read, buf, items, 4, &g) == 0);
    assert(g.count == 1);

    osm_maneuver_t next;
    assert(!osm_guidance_next(&g, 120.0f, 700.0f, &next));
    assert(osm_guidance_next(&g, 0.0f, 700.0f, &next));
    assert(next.type == OSM_MANEUVER_RIGHT);
    assert(next.distance_from_start_m == 100);

    /* Prochain virage : un enregistrement fait 17 octets ici (13 fixes + 4 de longueurs de noms, noms vides). */
    static const struct { uint8_t type; uint8_t dist; } rec[] = {
        {OSM_MANEUVER_STRAIGHT, 50}, {OSM_MANEUVER_SLIGHT_LEFT, 100}, {OSM_MANEUVER_RIGHT, 150},
        {OSM_MANEUVER_U_TURN_LEFT, 200}, {OSM_MANEUVER_ROUNDABOUT, 220}, {OSM_MANEUVER_ARRIVAL, 230},
        {OSM_MANEUVER_U_TURN, 240}, {OSM_MANEUVER_SLIGHT_RIGHT, 250}};
    uint8_t buf2[8 + 8 * 17] = {0};
    memcpy(buf2, "GCR1", 4);
    buf2[4] = 8;
    for (int k = 0; k < 8; k++) { buf2[8 + k * 17] = rec[k].type; buf2[8 + k * 17 + 1] = rec[k].dist; }
    osm_maneuver_t items2[8];
    osm_guidance_t g2;
    assert(osm_guidance_load(memory_read, buf2, items2, 8, &g2) == 0);
    assert(g2.count == 8);

    osm_turn_t t;
    assert(osm_guidance_next_turn(&g2, 0.0f, 700.0f, &t));          /* tout droit ignore */
    assert(t.idx == 1 && t.direction == -1 && t.angle_deg == 40 && !t.maneuver && t.dist_m == 100.0f);
    assert(!osm_guidance_next_turn(&g2, 0.0f, 90.0f, &t));          /* hors fenetre */
    assert(osm_guidance_next_turn(&g2, 120.0f, 700.0f, &t));
    assert(t.idx == 2 && t.direction == 1 && t.angle_deg == 90 && t.dist_m == 30.0f);
    assert(osm_guidance_next_turn(&g2, 160.0f, 700.0f, &t));        /* demi-tour a gauche */
    assert(t.idx == 3 && t.direction == -1 && t.angle_deg == 150 && t.dist_m == 40.0f);
    assert(osm_guidance_next_turn(&g2, 210.0f, 700.0f, &t));        /* rond-point */
    assert(t.idx == 4 && t.maneuver == 1);
    assert(osm_guidance_next_turn(&g2, 225.0f, 700.0f, &t));        /* arrivee ignoree, ancien demi-tour sans cote */
    assert(t.idx == 6 && t.direction == 1 && t.angle_deg == 150);
    assert(osm_guidance_next_turn(&g2, 241.0f, 700.0f, &t));        /* leger a droite */
    assert(t.idx == 7 && t.direction == 1 && t.angle_deg == 40);
    assert(!osm_guidance_next_turn(&g2, 251.0f, 700.0f, &t));
    assert(!t.found);
    return 0;
}

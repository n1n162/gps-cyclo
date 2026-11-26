#include "osm_guidance.h"
#include <string.h>

/* Partie fixe d'un enregistrement GCR1 : type (1 octet), distance depuis le depart en m (4),
 * latitude (4), longitude (4), petit-boutiste. Source de verite : tools/route_to_gcr1.py. */
#define GCR1_FIXED_SIZE 13

static int read_exact(osm_guidance_read_fn read, void *ctx, uint32_t offset,
                      void *dst, uint32_t len)
{
    return read ? read(ctx, offset, dst, len) : -1;
}

static uint16_t le16(const uint8_t *p)
{
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static float le_float(const uint8_t *p)
{
    uint32_t u = le32(p);
    float f;
    memcpy(&f, &u, sizeof(f));
    return f;
}

int osm_guidance_load(osm_guidance_read_fn read, void *ctx,
                      osm_maneuver_t *items, uint32_t capacity,
                      osm_guidance_t *out)
{
    if (!read || !items || !out || capacity == 0) return -1;
    memset(out, 0, sizeof(*out));

    uint8_t header[8];
    if (read_exact(read, ctx, 0, header, sizeof header) != 0) return -1;
    if (memcmp(header, "GCR1", 4) != 0) return -1;
    uint32_t count = le32(header + 4);
    if (count > capacity) return -1;

    uint32_t offset = 8;
    for (uint32_t i = 0; i < count; i++) {
        uint8_t fixed[GCR1_FIXED_SIZE];
        if (read_exact(read, ctx, offset, fixed, sizeof fixed) != 0) return -1;
        offset += sizeof fixed;

        osm_maneuver_t *m = &items[i];
        memset(m, 0, sizeof(*m));
        m->type = fixed[0];
        m->distance_from_start_m = le32(fixed + 1);
        m->lat = le_float(fixed + 5);
        m->lon = le_float(fixed + 9);

        uint8_t lens[4];
        if (read_exact(read, ctx, offset, lens, sizeof lens) != 0) return -1;
        offset += sizeof lens;
        uint16_t from_len = le16(lens);
        uint16_t to_len = le16(lens + 2);

        /* On lit au plus MAX_NAME - 1 octets, mais on avance de la longueur annoncee dans le fichier,
         * sinon un nom trop long decalerait la lecture des enregistrements suivants. */
        uint16_t from_keep = from_len < OSM_GUIDANCE_MAX_NAME ? from_len : OSM_GUIDANCE_MAX_NAME - 1;
        uint16_t to_keep = to_len < OSM_GUIDANCE_MAX_NAME ? to_len : OSM_GUIDANCE_MAX_NAME - 1;
        if (read_exact(read, ctx, offset, m->from_name, from_keep) != 0) return -1;
        offset += from_len;
        m->from_name[from_keep] = '\0';
        if (read_exact(read, ctx, offset, m->to_name, to_keep) != 0) return -1;
        offset += to_len;
        m->to_name[to_keep] = '\0';
    }

    out->items = items;
    out->count = count;
    out->capacity = capacity;
    return 0;
}

int osm_guidance_next(const osm_guidance_t *g, float route_distance_m,
                      float lookahead_m, osm_maneuver_t *out)
{
    if (!g || !g->items || !out || lookahead_m <= 0.0f) return 0;
    memset(out, 0, sizeof(*out));
    for (uint32_t i = 0; i < g->count; i++) {
        float distance = (float)g->items[i].distance_from_start_m - route_distance_m;
        if (distance >= 0.0f && distance <= lookahead_m) {
            *out = g->items[i];
            return 1;
        }
    }
    return 0;
}

int osm_guidance_next_turn(const osm_guidance_t *g, float pos_m, float lookahead_m, osm_turn_t *out)
{
    if (out) memset(out, 0, sizeof(*out));
    if (!g || !g->items || !out || lookahead_m <= 0.0f) return 0;
    for (uint32_t i = 0; i < g->count; i++) {
        const osm_maneuver_t *m = &g->items[i];
        int direction, angle, roundabout = 0;
        switch (m->type) {
        case OSM_MANEUVER_SLIGHT_LEFT:  direction = -1; angle = 40;  break;
        case OSM_MANEUVER_LEFT:         direction = -1; angle = 90;  break;
        case OSM_MANEUVER_SLIGHT_RIGHT: direction = 1;  angle = 40;  break;
        case OSM_MANEUVER_RIGHT:        direction = 1;  angle = 90;  break;
        case OSM_MANEUVER_U_TURN_LEFT:  direction = -1; angle = 150; break;
        case OSM_MANEUVER_U_TURN:       /* ancien type sans cote */
        case OSM_MANEUVER_U_TURN_RIGHT: direction = 1;  angle = 150; break;
        case OSM_MANEUVER_ROUNDABOUT:   direction = 1;  angle = 0; roundabout = 1; break;
        default: continue;
        }
        float dist = (float)m->distance_from_start_m - pos_m;
        if (dist < 0.0f) continue;
        if (dist > lookahead_m) break;
        out->found = 1;
        out->maneuver = roundabout;
        out->direction = direction;
        out->angle_deg = angle;
        out->idx = (int)i;
        out->dist_m = dist;
        memcpy(out->to_name, m->to_name, OSM_GUIDANCE_MAX_NAME);  /* nom deja termine par le chargeur */
        return 1;
    }
    return 0;
}

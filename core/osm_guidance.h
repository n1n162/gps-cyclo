#ifndef OSM_GUIDANCE_H
#define OSM_GUIDANCE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OSM_GUIDANCE_MAX_NAME 64

enum {
    OSM_MANEUVER_STRAIGHT = 0,
    OSM_MANEUVER_SLIGHT_LEFT,
    OSM_MANEUVER_LEFT,
    OSM_MANEUVER_SLIGHT_RIGHT,
    OSM_MANEUVER_RIGHT,
    OSM_MANEUVER_U_TURN,
    OSM_MANEUVER_ROUNDABOUT,
    OSM_MANEUVER_INTERSECTION,
    OSM_MANEUVER_ARRIVAL,
    OSM_MANEUVER_U_TURN_LEFT,   /* valeurs 9 et 10 : demi-tour avec son cote */
    OSM_MANEUVER_U_TURN_RIGHT
};

typedef int (*osm_guidance_read_fn)(void *ctx, uint32_t offset, void *dst, uint32_t len);

typedef struct {
    uint8_t type;
    uint32_t distance_from_start_m;
    float lat;
    float lon;
    char from_name[OSM_GUIDANCE_MAX_NAME];
    char to_name[OSM_GUIDANCE_MAX_NAME];
} osm_maneuver_t;

typedef struct {
    osm_maneuver_t *items;
    uint32_t count;
    uint32_t capacity;
} osm_guidance_t;

/* Prochain virage a afficher (fleche, texte, alerte). Memes champs que l'ancien guidance_turn_t,
 * plus le nom de la rue a prendre. Les types STRAIGHT, INTERSECTION et ARRIVAL ne donnent pas de fleche. */
typedef struct {
    int found;
    int maneuver;      /* 1 = rond-point */
    int direction;     /* -1 gauche, +1 droite */
    int angle_deg;     /* valeur representative : 40 leger, 90 virage, 150 demi-tour */
    int idx;           /* numero de la manoeuvre dans le fichier (une alerte par virage) */
    float dist_m;      /* distance restante jusqu'au virage */
    char to_name[OSM_GUIDANCE_MAX_NAME];
} osm_turn_t;

int osm_guidance_load(osm_guidance_read_fn read, void *ctx,
                      osm_maneuver_t *items, uint32_t capacity,
                      osm_guidance_t *out);

int osm_guidance_next(const osm_guidance_t *g, float route_distance_m,
                      float lookahead_m, osm_maneuver_t *out);

int osm_guidance_next_turn(const osm_guidance_t *g, float pos_m, float lookahead_m, osm_turn_t *out);

#ifdef __cplusplus
}
#endif
#endif

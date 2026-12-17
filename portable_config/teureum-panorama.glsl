//!PARAM trm_yaw
//!TYPE DYNAMIC float
//!MINIMUM -180.0
//!MAXIMUM 180.0
0.0

//!PARAM trm_pitch
//!TYPE DYNAMIC float
//!MINIMUM -89.0
//!MAXIMUM 89.0
0.0

//!PARAM trm_fov
//!TYPE DYNAMIC float
//!MINIMUM 40.0
//!MAXIMUM 120.0
90.0

//!HOOK MAIN
//!BIND HOOKED
//!DESC Teureum panorama
// GPL-2.0-or-later. Perspective camera looking into a monoscopic equirectangular frame.
vec4 hook() {
    vec2 pos = HOOKED_pos * 2.0 - 1.0;
    pos.y *= -9.0 / 16.0;
    vec3 ray = normalize(vec3(pos * tan(radians(0.5 * trm_fov)), 1.0));
    float pitch = radians(trm_pitch);
    float y = cos(pitch)*ray.y + sin(pitch)*ray.z;
    float z = cos(pitch)*ray.z - sin(pitch)*ray.y;
    float lon = atan(ray.x,z) + radians(trm_yaw);
    float lat = asin(clamp(y,-1.0,1.0));
    vec2 uv = vec2(fract(0.5 + lon / 6.28318530718), 0.5 - lat / 3.14159265359);
    return HOOKED_tex(uv);
}

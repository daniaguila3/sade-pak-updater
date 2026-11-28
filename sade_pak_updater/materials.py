"""Materiales que el parche 1.112 renombró, movió o eliminó.

Si un mod pide un material que ya no existe, el juego dibuja la textura por
defecto (cuadros grises). Aquí se redirigen a sus equivalentes actuales.
"""
import re

GLASS = '/Game/SanAndreas/Vehicles/MI_Vehicle_Glass_SA_VGD'
GLASS_SHATTER = '/Game/SanAndreas/Vehicles/MI_Vehicle_Glass_Shatter_SA_VGD'

# Materiales base que en la 1.112 están en /Game/Common/Materials (antes en /Game/Common).
COMMON_MATERIALS_1112 = frozenset(n.lower() for n in (
    'MI_BulletTrace_Base', 'MI_CarVelocityGlove_Base', 'MI_Character_Asian_P_Base',
    'MI_Character_Base', 'MI_Character_Black_P_Base', 'MI_Character_Clothes_2Sided_Base',
    'MI_Character_Clothes_Base', 'MI_Character_Clothes_P_Base', 'MI_Character_Eyes_Base',
    'MI_Character_Glass_1Sided_Base', 'MI_Character_Glass_Base', 'MI_Character_Hair_P_Base',
    'MI_Character_Latin_P_Base', 'MI_Character_Masked_Base', 'MI_Character_Tattoo_Base',
    'MI_Character_TripleBlend_Base', 'MI_Character_White_Base', 'MI_Character_White_P_Base',
    'MI_Character_White_SkinOnly_Base', 'MI_Character_White_SkinOnly_P_Base',
    'MI_Decal_BloodPool_Base', 'MI_Decal_Interior_Base', 'MI_Decal_Interior_P_Base',
    'MI_Decal_KeepSurfaceNormal_Base', 'MI_Decal_LitWindow_Base', 'MI_Decal_Skidmark_Base',
    'MI_Decal_Smolder_Base', 'MI_Decal_SprayTag_Base', 'MI_Decal_Static_Base',
    'MI_Decal_Static_Detail_Base', 'MI_Decal_Static_Detail_P_Base', 'MI_Decal_Static_P_Base',
    'MI_Dirty_Water_Base', 'MI_Emissive_2Sided_Base', 'MI_Emissive_2Sided_P_Base',
    'MI_Emissive_Additive_Base', 'MI_Emissive_Additive_P_Base', 'MI_Emissive_Base',
    'MI_Emissive_EmergencyOpposite_Base', 'MI_Emissive_Emergency_Base',
    'MI_Emissive_MaskedDither_Base', 'MI_Emissive_MaskedDither_P_Base',
    'MI_Emissive_Masked_Base', 'MI_Emissive_Masked_P_Base', 'MI_Emissive_OnlyNight_Base',
    'MI_Emissive_OnlyNight_P_Base', 'MI_Emissive_P_Base', 'MI_Emissive_Trans_Base',
    'MI_Emissive_Trans_P_Base', 'MI_Env_2sided_Base', 'MI_Env_2sided_P_Base', 'MI_Env_Base',
    'MI_Env_Detail_2sided_Base', 'MI_Env_Detail_2sided_P_Base', 'MI_Env_Detail_Base',
    'MI_Env_Detail_P_Base', 'MI_Env_Glass_1sided_Base', 'MI_Env_Glass_Base',
    'MI_Env_Masked_1sided_Base', 'MI_Env_Masked_1sided_P_Base', 'MI_Env_Masked_Base',
    'MI_Env_Masked_Fence_Base', 'MI_Env_Masked_Fence_P_Base', 'MI_Env_Masked_Grass_Base',
    'MI_Env_Masked_Grass_P_Base', 'MI_Env_Masked_NoSign_Base', 'MI_Env_Masked_NoSign_P_Base',
    'MI_Env_Masked_P_Base', 'MI_Env_Mirror_Base', 'MI_Env_P_Base', 'MI_Env_Parallax_Base',
    'MI_Env_Parallax_P_Base', 'MI_Env_Road_Base', 'MI_Env_Road_P_Base',
    'MI_Env_Scrolling_Base', 'MI_Env_Scrolling_P_Base', 'MI_Env_Trans_Base',
    'MI_FarCorona_Base', 'MI_Foliage_Base', 'MI_Foliage_Leaves_Base',
    'MI_Foliage_Leaves_Wind_Base', 'MI_Foliage_Masked_Base', 'MI_Foliage_Masked_Wind_Base',
    'MI_Foliage_Wind_Base', 'MI_GenericCorona_Base', 'MI_Grass_Base', 'MI_Grass_Foliage_Base',
    'MI_HeadlightRibbon_Base', 'MI_HeadlightRibbon_Emissive_Base', 'MI_HiddenRadar_Base',
    'MI_ImpostorDistant_Base', 'MI_Impostor_Base', 'MI_Impostor_Streetlight_Base',
    'MI_Lake_Water_Base', 'MI_LightDecal_Base', 'MI_LightDecal_Proxy_Base', 'MI_MapProxy_Base',
    'MI_Marker_Base_Additive', 'MI_Marker_Base_Dithered', 'MI_MaskedSpotLight_Base',
    'MI_Muddy_Water_Base', 'MI_Neon_Base', 'MI_Neon_OnlyNight_Base',
    'MI_Neon_OnlyNight_P_Base', 'MI_Neon_P_Base', 'MI_Particle_Additive_Base',
    'MI_Particle_Additive_Premult_Base', 'MI_Particle_Additive_UnlitPremult_Base',
    'MI_Particle_Additive_Unlit_Base', 'MI_Particle_Alpha_Base',
    'MI_Particle_Alpha_Unlit_Base', 'MI_Particle_Distort_Base', 'MI_Particle_Masked_Base',
    'MI_Particle_PBR_Base', 'MI_Particle_SingleChannel_Base', 'MI_Player_Character_Eyes_Base',
    'MI_Pool_Water_Base', 'MI_Procedural_Water_Base', 'MI_RadarBlip_Base',
    'MI_RadarFlying_Base', 'MI_RadarPath_Base', 'MI_RadarRenderInterior_Base',
    'MI_RadarRender_Base', 'MI_RadarTerritory_Base', 'MI_Radar_Base',
    'MI_ReflectionCorona_Base', 'MI_SubUV_Trans_P_Base', 'MI_Terrain_Base',
    'MI_Terrain_Blend_TexTex_Base', 'MI_Terrain_Blend_TexTex_P_Base',
    'MI_Terrain_Blend_TexWorld_Base', 'MI_Terrain_Blend_TexWorld_P_Base',
    'MI_Terrain_Blend_WorldTex_Base', 'MI_Terrain_Blend_WorldTex_P_Base',
    'MI_Terrain_Blend_WorldWorld_Base', 'MI_Terrain_Blend_WorldWorld_P_Base',
    'MI_Terrain_P_Base', 'MI_Terrain_Road_Base', 'MI_Terrain_Road_P_Base',
    'MI_Terrain_WorldTile_Base', 'MI_Terrain_WorldTile_P_Base', 'MI_Vehicle_Decal_Base',
    'MI_Vehicle_Decal_P_Base', 'MI_Vehicle_Glass_Base', 'MI_Vehicle_Glass_Cracked_Base',
    'MI_Vehicle_Glass_Cracked_Cube_Base', 'MI_Vehicle_Glass_Cracked_Planar_Base',
    'MI_Vehicle_Glass_Cube_Base', 'MI_Vehicle_Glass_Planar_Base', 'MI_Vehicle_Lights_Base',
    'MI_Vehicle_Mirror_Base', 'MI_Vehicle_Mirror_Cube_Base', 'MI_Vehicle_Mirror_Planar_Base',
    'MI_Vehicle_Misc_Base', 'MI_Vehicle_Misc_P_Base', 'MI_Vehicle_PaintCustom_Base',
    'MI_Vehicle_PaintCustom_Cube_Base', 'MI_Vehicle_PaintCustom_Planar_Base',
    'MI_Vehicle_PaintUseBC_Base', 'MI_Vehicle_PaintUseBC_Cube_Base',
    'MI_Vehicle_PaintUseBC_Planar_Base', 'MI_Vehicle_Paint_Base', 'MI_Vehicle_Paint_Cube_Base',
    'MI_Vehicle_Paint_Planar_Base', 'MI_WaterWake_Base', 'MI_Water_Base', 'MI_Waterfall_Base',
    'MI_WetRoads_Base', 'MI_Window_Com_Base', 'MI_Window_Com_P_Base',
    'MI_Window_CubePX_Com_Base', 'MI_Window_CubePX_Com_P_Base', 'MI_Window_CubePX_Res_Base',
    'MI_Window_CubePX_Res_P_Base', 'MI_Window_CubePX_Sparse_Base',
    'MI_Window_CubePX_Sparse_P_Base', 'MI_Window_Cube_Com_Base', 'MI_Window_Cube_Com_P_Base',
    'MI_Window_Cube_Res_Base', 'MI_Window_Cube_Res_P_Base', 'MI_Window_Cube_Sparse_Base',
    'MI_Window_Cube_Sparse_P_Base', 'MI_Window_Glass_Base', 'MI_Window_PX_Com_Base',
    'MI_Window_PX_Com_P_Base', 'MI_Window_PX_Res_Base', 'MI_Window_PX_Res_P_Base',
    'MI_Window_PX_Sparse_Base', 'MI_Window_PX_Sparse_P_Base', 'MI_Window_Res_Base',
    'MI_Window_Res_P_Base', 'MI_Window_Sparse_Base', 'MI_Window_Sparse_P_Base',
))

_RX_GLASS = re.compile(r'(?i)^/Game/SanAndreas/Vehicles/(Base/)?MI_vehiclegeneric256_FFFFFF(?!FF)[0-9A-F]{2}$')
_RX_SHATTER = re.compile(r'(?i)^/Game/SanAndreas/Vehicles/(Base/)?MI_vehicleshatter128(_[0-9A-F]{8})?$')
_RX_COMMON = re.compile(r'(?i)^/Game/Common/(MI_[^/]+)$')


def package_to_file(pkg):
    """/Game/X/Y -> gameface/content/x/y.uasset (en minúsculas, para comparar)."""
    return ('Gameface/Content/' + pkg[len('/Game/'):] + '.uasset').lower()


def replacement(pkg):
    """Equivalente en la 1.112 de un material que ya no existe, o None."""
    if _RX_GLASS.match(pkg):
        return GLASS
    if _RX_SHATTER.match(pkg):
        return GLASS_SHATTER
    m = _RX_COMMON.match(pkg)
    if m and m.group(1).lower() in COMMON_MATERIALS_1112:
        return '/Game/Common/Materials/' + m.group(1)
    return None


def plan_renames(packages, exists):
    """packages: rutas /Game/... importadas.
    exists(ruta) -> True/False, o None si no se sabe (no hay lista del juego).

    Devuelve ({nombre_minúsculas: nuevo}, [(antes, después)], [rutas que faltan]).
    """
    mapping = {}
    applied = []
    missing = []
    for pkg in sorted(set(packages)):
        if not pkg.startswith('/Game/'):
            continue
        state = exists(pkg)
        if state:
            continue
        new = replacement(pkg)
        if new is None:
            if state is False:
                missing.append(pkg)
            continue
        mapping[pkg.lower()] = new
        old_short = pkg.rsplit('/', 1)[1]
        new_short = new.rsplit('/', 1)[1]
        if old_short.lower() != new_short.lower():
            mapping[old_short.lower()] = new_short
        applied.append((pkg, new))
    return mapping, applied, missing

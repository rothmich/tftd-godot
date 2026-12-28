# Orbital Geoscape

Godot 4.6.3 loads the orbital renderer automatically when the local Earth pack is present. The original map takes over if the required layers are missing or you set `TFTD_ORBIT=0`. No game files or Earth textures are included here. See [Build and check](#build-and-check) below.

## Using the globe

After building the pack, launch the game and enter a campaign. The regular Geoscape scene owns the camera, command strip and clock. Hold the **left or middle mouse button** and drag to turn Earth. The surface follows your pointer. Roll the **wheel up** to move closer to the place under the pointer or **down** to pull back. Rapid wheel steps accumulate, and partial steps work with a high-resolution wheel. Drag **up with the right mouse button** to tilt toward the horizon. Drag down to return overhead. **Shift + left drag** works too. Vertical movement pivots around the location where you started. Scroll during a tilt to zoom around the same pivot. Press **Space** to pause. The three views share the same coordinates.

| Control | Result |
| --- | --- |
| Orbit | Satellite land colour, wind-dependent water glint, two moving cloud layers, projected cloud shadows, twilight, city lights and atmospheric scattering |
| Seabed | Lowered sea floor with depth colour, shelf breaks, ridges, seamounts, trenches and a stable north-west light for reading terrain after dark |
| Chart | Campaign land and sea polygons, 10° graticule and highlighted placement boundaries |
| O | Cycle through the three modes, including during site selection |
| Right drag or Shift + left drag | Adjust camera tilt continuously from overhead to 78°. Right-click retains its cancel action while placing a base |
| T or Tilt | Look north over the selected area at a 66° tilt. Toggle again to restore the previous zoom. Available outside placement and dialogs |
| L | Toggle geographic annotations. Campaign contact names follow the existing labels preference |
| Pointer | Inspect approximate elevation or depth at the cursor. In Chart the readout reports campaign land or sea |

Click without dragging to select a contact or propose a base site. Small pointer tremors are ignored. Releasing over the command strip ends the drag. Changing focus cancels it. The wheel leaves the map alone over the command strip and dialogs. A drag starting against empty space turns the globe by a distance scaled to the viewport. Rotation stops at 85° north or south. At the horizon and poles, the camera can run out of room to hold the exact point under the pointer.

The game still uses the player's WORLD.DAT for placement, movement and encounters. Its polygon coastlines can disagree with satellite geography. Switch to Chart to see those edges. Installations without the orbital pack retain the legacy globe. New art does not change save schemas.

## Source imagery and relief

- [NASA Blue Marble Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/) supplies the July 2004 land composite by Reto Stöckli, NASA Earth Observatory. The full input is 21600 × 10800. Ocean colour rendering combines satellite coastal information and depth.
- [NASA Earth at Night](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) supplies the 2016 Black Marble VIIRS composite at 13500 × 6750. The light mask emphasizes warm detections and attenuates the underlying blue basemap. At close range, a procedural street pattern modulates the satellite light intensity. A separate 3D layer generates stepped buildings with illuminated windows on land around 115 city anchors. These skylines illustrate the locations. Individual streets and buildings are fictional, their scale is exaggerated, and the label priorities use approximate metropolitan size.
- [NASA Blue Marble clouds](https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/) by Reto Stöckli with enhancements by Robert Simmon supply a cloud-only 8192 × 4096 MODIS mosaic. The [original TIFF](https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57747/cloud_combined_8192.tif) was obtained through a [mirror with its SHA-256](https://github.com/voltura/voltura-worlds/blob/main/assets/orbit/ATTRIBUTION.md). Its digest was checked before use. An earlier daily observation layer was discarded because of orbital gaps. The coverage field drifts with campaign time. An eye ray intersects two spherical cloud volumes. Six samples in the lower layer and three in the higher layer integrate three-dimensional density and scattered light. Cloud attenuation decreases at the closest zoom for readability. A solar projection casts soft cloud shadows. This effect is visible over the planet in Orbit mode. The imagery does not change with real weather.
- [NOAA NCEI ETOPO 2022](https://doi.org/10.25921/fd45-gt74) supplies the 60-arc-second global ice-surface elevation raster. That grid supplies global heights and ocean depths. A connected-ocean mask separates ocean water from inland depressions. Sampling is periodic in longitude. A colour-coded 8-bit height map has about 71 m per code above and 86 m below sea level. Measurements are approximate and are unsuitable for navigation.

- The [NOAA 15 arc-second surface data](https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/15s_surface_elev_gtif/) now cover the full globe. All 288 source tiles form a grid of 86,400 × 43,200 samples. The build checks GeoTIFF coordinates and dimensions before converting elevations in metres to half floats, then constructs the mip chain and compresses each page with Zstandard. The 15 arc-second spacing is four times finer on each axis than the 60 arc-second overview. Survey detail varies, especially on the ocean floor. Differences in the underlying survey tracks can remain visible.
- A background thread reads nearby pages from disk. Each of the 1,152 pages covers 7.5° × 7.5° and carries a 28-sample border copied from its neighbors. Longitude wraps at the date line. Edge samples extend to the poles. The GPU samples the same heights used by the CPU cursor and city placement. The rasterizer interpolates the mesh between vertices, so picking on extreme slopes remains approximate. The campaign rules keep their own surface. Before streaming, the game checks every page entry in the local manifest. Before decompressing each page, it compares the compressed bytes with that page's SHA-256. A missing, short or changed page falls back to the global elevation map instead of blocking the globe.
- The old four-region atlas remains available as an intermediate level during loading. The low-memory mode uses the global overview without the regional atlas or the new page cache. These maps do not require network access during play.

The campaign clock moves the Sun with the existing seasonal declination and UTC formula. Daytime ground colour, city distribution and clouds come from separate historical observation periods. The game does not simulate monthly snow, historical weather or city growth. NASA and NOAA do not endorse this project.

## Detail and performance

The high-detail version builds colour and slope maps at 16384 × 8192 directly from the full source grids. An 8192 × 4096 pair is available on devices with lower texture limits, or when TFTD_EARTH_8K=1. Night lights, cloud density and vertex height are each 8192 × 4096. Precomputed mip chains and native BC7 compression avoid image conversion at startup. The high-detail global maps use about 469 MiB of texture payload. Regional normals and elevations add 132 MiB of GPU texture data and about 49 MiB of CPU height data. The streamed cache holds up to 32 pages, about 280 MiB each for GPU and CPU storage at capacity, plus transient reads. At most one page is uploaded per frame and new pages fade in. The 4.96 GB of runtime pages stay on disk. Set TFTD_EARTH_8K=1 before launch for the 213 MiB global texture option with streaming and regional data disabled. These estimates exclude meshes, framebuffers and driver overhead.

The 2048-segment sphere has about 4.2 million triangles at full detail. Elevation changes the actual vertex positions. As the eye approaches the surface, the vertex shader concentrates the existing triangles around the camera target. The closest wheel setting puts the eye 0.07 globe radii above the reference surface in the straight-down view. This gives about 2.57 times the previous magnification at the center of the map. Height exaggeration is about 8.5× on land and 11.5× on the exposed seafloor, chosen for visibility at planetary scale. Local slope shading and short height-field shadows give ridges definition. Atmosphere and water use raster shaders. This view uses the stock renderer.

## Build and check

Follow [Build from source](../README.md#build-from-source) first, including the path to your game data. Use Python 3.12 and a virtual environment for the build tools. Initial preparation downloads the NASA and NOAA data. The game reads the local cache offline.

```powershell
python -m venv cache/earth-env
. ./cache/earth-env/Scripts/Activate.ps1
python -m pip install -r tools/fidelity/earth-requirements.txt
python tools/fidelity/earth_optical.py
python tools/fidelity/earth_topography.py
python tools/fidelity/earth_clouds.py
python tools/fidelity/earth_pack.py
python tools/fidelity/earth_pack.py --verify
```

To add the optional 16K detail, four regional tiles and finally the worldwide 15 arc-second pack, continue in this order.

```powershell
python tools/fidelity/earth_detail.py
python tools/fidelity/earth_detail.py --verify
python tools/fidelity/earth_regions.py
python tools/fidelity/earth_region_pack.py
python tools/fidelity/earth_regions.py --verify
python tools/fidelity/earth_region_pack.py --verify
python tools/fidelity/earth_sources.py
python tools/fidelity/earth_planet.py
python tools/fidelity/earth_sources.py --verify
python tools/fidelity/earth_planet.py --verify
```

The 16K, regional and worldwide steps are optional for the ordinary pack. Allow about 18 GB of disk space for the worldwide sources, conversion intermediates and finished pages. Verification rebuilds the reference pages from the cached sources and compares every sample, border and mip. Run the regional source step before its pack step. Runtime textures and source manifests are under cache/fidelity/earth and excluded from Git.

## Run the preview

From the checkout root in PowerShell, point the game at the prepared local maps. The stock Godot executable must be on your PATH.

```powershell
Remove-Item Env:TFTD_ORBIT -ErrorAction SilentlyContinue
godot --path project
```

For the 8K overview without regional or worldwide streaming, also set `$env:TFTD_EARTH_8K = '1'` before launching. To return to the ordinary globe, set `$env:TFTD_ORBIT = '0'`. None of these switches change a saved campaign. The original map keeps its own camera, marker selection, zoom limits and controls. The orbital camera is created only when the orbital renderer loads.

## Regression checks

After installing the Python dependencies, run `python tests/earth_pages.py` to test date-line wrapping, polar borders, mipmaps, compression and invalid manifests on small synthetic grids without downloading any imagery. Verification uses temporary files for those fixtures. For the real pack, `earth_planet.py --verify` rewrites the intermediate half-float grids in the cache and compares the installed pages without replacing them.

With the full pack built and low-memory mode off, run each command from the checkout root. The planet test uses the 15 arc-second page data. Tests use synthetic input. They check camera state and map data, and a rendered check is still needed for shader appearance.

```powershell
Remove-Item Env:TFTD_ORBIT -ErrorAction SilentlyContinue
$env:TFTD_EARTH_8K = '0'
godot --headless --path project --script ../tests/earth.gd
godot --headless --path project --fixed-fps 60 --script ../tests/earth_mouse.gd
godot --headless --path project --script ../tests/earth_cities.gd
godot --headless --path project --script ../tests/earth_planet.gd
```

To capture fixed camera views, run with a display and the Forward+ renderer. Stock headless Godot has no framebuffer. The captures are written to `cache/fidelity/earth/review/planet/`. Add `--quick` after the argument separator for 1600 × 900 instead of 3840 × 2160.

```powershell
godot --path project --script ../tests/planet_review.gd -- --only day tonga tokyo andes
```

This is a source preview. It has no installer and does not include a ready-made asset pack. A fresh checkout using the ordinary release download will not show the preview. For a review, check coastal placement against Chart, tilt at a mountain range, cross the date line and verify that campaign markers remain selectable after a zoom.

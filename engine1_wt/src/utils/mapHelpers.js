import L from 'leaflet';

// Standard OpenStreetMap tiles (open-source cartography, zero Google Maps or API-key dependency).
export const OSM_TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

export const ROUTE_COLOR_MAP = {
  'RT-HUB-01': '#35C8E8', // Cargo Auto - Hubballi corridor
  'RT-HUB-02': '#3978F6', // Mini Tempo - Hubballi central
  'RT-DHW-03': '#20C997', // Delivery Truck - Dharwad NH-48 corridor
};

/** Attaches OpenStreetMap street tiles for Hubballi-Dharwad visualization. */
export function attachOsmTileLayer(map) {
  return L.tileLayer(OSM_TILE_URL, {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(map);
}

/**
 * Maps a pharmacy's city zone and index to its primary dispatch route metadata
 * so markers and route filters stay color-consistent across Manager and Driver views.
 */
export function resolveRouteMeta(pharmacy, index) {
  if (pharmacy.city === 'Dharwad') {
    return { routeTag: 'RT-DHW-03', routeColor: ROUTE_COLOR_MAP['RT-DHW-03'] };
  }
  if (index === 1) {
    return { routeTag: 'RT-HUB-02', routeColor: ROUTE_COLOR_MAP['RT-HUB-02'] };
  }
  return { routeTag: 'RT-HUB-01', routeColor: ROUTE_COLOR_MAP['RT-HUB-01'] };
}

/** Builds a Leaflet divIcon for the Central Warehouse origin/return hub. */
export function createWarehouseDivIcon(variant = 'route') {
  if (variant === 'pharmacy') {
    return L.divIcon({
      className: 'mr-custom-map-icon',
      html: `
        <div class="mr-map-pin pin-warehouse animate-pulse-glow">
          <div class="pin-inner">WH</div>
          <div class="pin-pulse"></div>
        </div>
      `,
      iconSize: [36, 36],
      iconAnchor: [18, 18],
    });
  }

  return L.divIcon({
    className: 'mr-custom-div-icon',
    html: `
      <div class="mr-map-marker marker-warehouse animate-pulse-glow">
        <div class="marker-core">WH</div>
        <div class="marker-beacon"></div>
      </div>
    `,
    iconSize: [38, 38],
    iconAnchor: [19, 19],
  });
}

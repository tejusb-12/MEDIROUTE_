import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { DEV_WAREHOUSE, DEV_PHARMACIES } from '../../fixtures/pharmaciesData';
import {
  attachOsmTileLayer,
  createWarehouseDivIcon,
  ROUTE_COLOR_MAP,
} from '../../utils/mapHelpers';
import './map.css';

const PREVIEW_ROUTE_SEGMENTS = [
  { color: ROUTE_COLOR_MAP['RT-HUB-01'], pharmacyIndices: [0, 1, 2] },
  { color: ROUTE_COLOR_MAP['RT-HUB-02'], pharmacyIndices: [3, 4] },
];

export const PharmacyMap = ({
  height = '360px',
  selectedPharmacyId = null,
  onSelectPharmacy,
  showRoutes = true,
}) => {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    const whCoords = [DEV_WAREHOUSE.coordinates.lat, DEV_WAREHOUSE.coordinates.lng];
    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: whCoords,
        zoom: 12,
        zoomControl: true,
        attributionControl: false,
      });
      attachOsmTileLayer(map);
      mapInstanceRef.current = map;
    }

    const map = mapInstanceRef.current;

    // Clear stale overlays before re-rendering updated selection or route toggle.
    map.eachLayer((layer) => {
      if (layer instanceof L.Marker || layer instanceof L.Polyline) {
        map.removeLayer(layer);
      }
    });

    const whMarker = L.marker(whCoords, {
      icon: createWarehouseDivIcon('pharmacy'),
      title: DEV_WAREHOUSE.name,
    }).addTo(map);

    whMarker.bindPopup(`
      <div class="mr-map-popup theme-manager">
        <span class="popup-tag">ORIGIN & RETURN LOGISTICS HUB</span>
        <h4>${DEV_WAREHOUSE.name}</h4>
        <p>${DEV_WAREHOUSE.address}</p>
        <div class="popup-meta">
          <span>Operating: ${DEV_WAREHOUSE.operatingHours}</span>
          <span>Bays: ${DEV_WAREHOUSE.dispatchBays}</span>
        </div>
      </div>
    `);

    DEV_PHARMACIES.forEach((pharm, idx) => {
      const isSelected = selectedPharmacyId === pharm.id;
      const pinColor = isSelected ? 'pin-selected' : pharm.city === 'Dharwad' ? 'pin-dharwad' : 'pin-hubballi';

      const pharmacyIcon = L.divIcon({
        className: 'mr-custom-map-icon',
        html: `
          <div class="mr-map-pin ${pinColor} ${isSelected ? 'selected' : ''}">
            <div class="pin-inner">P${idx + 1}</div>
          </div>
        `,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });

      const marker = L.marker([pharm.coordinates.lat, pharm.coordinates.lng], {
        icon: pharmacyIcon,
        title: pharm.name,
      }).addTo(map);

      marker.bindPopup(`
        <div class="mr-map-popup theme-manager">
          <span class="popup-tag">${pharm.city.toUpperCase()} • ${pharm.type}</span>
          <h4>${pharm.name}</h4>
          <p>${pharm.address}</p>
          <div class="popup-meta">
            <strong>Window: ${pharm.deliveryWindowFormatted}</strong>
            <span>Active Orders: ${pharm.activeOrdersCount}</span>
          </div>
        </div>
      `);

      marker.on('click', () => onSelectPharmacy?.(pharm));
    });

    if (showRoutes) {
      PREVIEW_ROUTE_SEGMENTS.forEach(({ color, pharmacyIndices }) => {
        const path = [
          whCoords,
          ...pharmacyIndices.map((idx) => [
            DEV_PHARMACIES[idx].coordinates.lat,
            DEV_PHARMACIES[idx].coordinates.lng,
          ]),
          whCoords,
        ];
        L.polyline(path, { color, weight: 3, opacity: 0.8, dashArray: '6, 6' }).addTo(map);
      });
    }
  }, [selectedPharmacyId, showRoutes, onSelectPharmacy]);

  return (
    <div className="mr-pharmacy-map-wrapper" style={{ height }}>
      <div ref={mapContainerRef} className="mr-map-container" />
      <div className="mr-map-legend">
        <div className="legend-item">
          <span className="legend-dot dot-wh" />
          <span>Warehouse (Origin/Return)</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot dot-hub" />
          <span>Hubballi Pharmacies</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot dot-dhw" />
          <span>Dharwad Pharmacies</span>
        </div>
      </div>
    </div>
  );
};

export default PharmacyMap;

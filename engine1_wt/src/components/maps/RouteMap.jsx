import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  Maximize2,
  Minimize2,
  ZoomIn,
  ZoomOut,
  Compass,
  MapPin,
  Building2,
  Clock,
  Phone,
  Info,
  Layers,
  X,
} from 'lucide-react';
import { DEV_WAREHOUSE, DEV_PHARMACIES } from '../../fixtures/pharmaciesData';
import {
  attachOsmTileLayer,
  createWarehouseDivIcon,
  resolveRouteMeta,
  ROUTE_COLOR_MAP,
} from '../../utils/mapHelpers';
import './routeMap.css';

const DRIVER_COLORS = ROUTE_COLOR_MAP;

export const RouteMap = ({
  height = '420px',
  routes = null,
  activeRouteId = 'ALL', // 'ALL' | 'RT-HUB-01' | 'RT-HUB-02' | 'RT-DHW-03'
  selectedStopId = null,
  onSelectStop,
  showStopPanel = true,
  interactive = true,
  className = '',
}) => {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersRef = useRef([]);
  const polylinesRef = useRef([]);

  const [activeStopInfo, setActiveStopInfo] = useState(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [DEV_WAREHOUSE.coordinates.lat, DEV_WAREHOUSE.coordinates.lng],
        zoom: 12,
        zoomControl: false,
        attributionControl: false,
      });

      attachOsmTileLayer(map);
      mapInstanceRef.current = map;
    }

    const map = mapInstanceRef.current;

    markersRef.current.forEach((m) => map.removeLayer(m));
    markersRef.current = [];
    polylinesRef.current.forEach((p) => map.removeLayer(p));
    polylinesRef.current = [];

    const bounds = L.latLngBounds();
    const whCoords = [DEV_WAREHOUSE.coordinates.lat, DEV_WAREHOUSE.coordinates.lng];
    bounds.extend(whCoords);

    const whMarker = L.marker(whCoords, {
      icon: createWarehouseDivIcon('route'),
      title: DEV_WAREHOUSE.name,
      zIndexOffset: 1000,
    }).addTo(map);

    whMarker.bindPopup(`
      <div class="mr-leaflet-popup">
        <span class="popup-badge badge-wh">CENTRAL WAREHOUSE (ORIGIN & RETURN)</span>
        <h4 class="popup-title">${DEV_WAREHOUSE.name}</h4>
        <p class="popup-address">${DEV_WAREHOUSE.address}</p>
        <div class="popup-specs">
          <span>Shift: <strong>${DEV_WAREHOUSE.operatingHours}</strong></span>
          <span>Bays: <strong>${DEV_WAREHOUSE.dispatchBays} Available</strong></span>
        </div>
      </div>
    `);

    whMarker.on('click', () => {
      setActiveStopInfo({
        isWarehouse: true,
        title: DEV_WAREHOUSE.name,
        subtitle: DEV_WAREHOUSE.category,
        address: DEV_WAREHOUSE.address,
        coords: `${DEV_WAREHOUSE.coordinates.lat}° N, ${DEV_WAREHOUSE.coordinates.lng}° E`,
        hours: DEV_WAREHOUSE.operatingHours,
        contact: DEV_WAREHOUSE.contactPerson,
        phone: DEV_WAREHOUSE.phone,
      });
      if (onSelectStop) onSelectStop({ isWarehouse: true, ...DEV_WAREHOUSE });
    });

    markersRef.current.push(whMarker);

    // 2. ADD PHARMACY STOP MARKERS
    DEV_PHARMACIES.forEach((pharm, idx) => {
      const stopNum = idx + 1;
      const pharmCoords = [pharm.coordinates.lat, pharm.coordinates.lng];
      bounds.extend(pharmCoords);

      const { routeColor, routeTag } = resolveRouteMeta(pharm, idx);

      // Filter by activeRouteId if selected
      const isVisible = activeRouteId === 'ALL' || activeRouteId === routeTag;
      if (!isVisible) return;

      const isSelected = selectedStopId === pharm.id;

      const stopIcon = L.divIcon({
        className: 'mr-custom-div-icon',
        html: `
          <div class="mr-map-marker marker-stop ${isSelected ? 'is-selected' : ''}" style="--marker-color: ${routeColor}">
            <div class="marker-core">${stopNum}</div>
            <div class="marker-city-tag">${pharm.city.substring(0, 3).toUpperCase()}</div>
          </div>
        `,
        iconSize: [32, 32],
        iconAnchor: [16, 16],
      });

      const marker = L.marker(pharmCoords, {
        icon: stopIcon,
        title: `${stopNum}. ${pharm.name}`,
        zIndexOffset: isSelected ? 900 : 500,
      }).addTo(map);

      marker.bindPopup(`
        <div class="mr-leaflet-popup">
          <span class="popup-badge" style="background: ${routeColor}22; color: ${routeColor}; border: 1px solid ${routeColor}55;">
            STOP ${stopNum} • ${pharm.city.toUpperCase()}
          </span>
          <h4 class="popup-title">${pharm.name}</h4>
          <p class="popup-address">${pharm.address}</p>
          <div class="popup-specs">
            <span>Window: <strong>${pharm.deliveryWindowFormatted}</strong></span>
            <span>Contact: <strong>${pharm.contactPerson}</strong></span>
          </div>
        </div>
      `);

      marker.on('click', () => {
        setActiveStopInfo({
          isWarehouse: false,
          stopNum,
          routeTag,
          routeColor,
          title: pharm.name,
          subtitle: `${pharm.type} (${pharm.city})`,
          address: pharm.address,
          window: pharm.deliveryWindowFormatted,
          contact: pharm.contactPerson,
          phone: pharm.phone,
          ordersCount: pharm.activeOrdersCount,
          coords: `${pharm.coordinates.lat}° N, ${pharm.coordinates.lng}° E`,
        });
        if (onSelectStop) onSelectStop(pharm);
      });

      markersRef.current.push(marker);
    });

    // 3. DRAW DAA ROUTE POLYLINES FROM HUBBALLI WAREHOUSE TO PHARMACY STOPS
    if (Array.isArray(routes) && routes.length > 0) {
      routes.forEach((routeObj) => {
        const stopCoords = (routeObj.stops || [])
          .filter((s) => Number.isFinite(Number(s.lat)) && Number.isFinite(Number(s.lng)))
          .map((s) => [Number(s.lat), Number(s.lng)]);

        if (stopCoords.length >= 2) {
          const closedLoop = [...stopCoords, whCoords];
          const poly = L.polyline(closedLoop, {
            color: routeObj.color || '#3978F6',
            weight: 4,
            opacity: 0.85,
          }).addTo(map);
          poly.bindTooltip(`${routeObj.name || routeObj.id} (DAA Route)`);
          polylinesRef.current.push(poly);
        }
      });
    } else {
      const routeBuckets = { 'RT-HUB-01': [], 'RT-HUB-02': [], 'RT-DHW-03': [] };
      DEV_PHARMACIES.forEach((pharm, idx) => {
        const { routeTag } = resolveRouteMeta(pharm, idx);
        if (activeRouteId === 'ALL' || activeRouteId === routeTag) {
          routeBuckets[routeTag].push([pharm.coordinates.lat, pharm.coordinates.lng]);
        }
      });

      Object.entries(routeBuckets).forEach(([tag, pts]) => {
        if (pts.length === 0) return;
        const poly = L.polyline([whCoords, ...pts, whCoords], {
          color: DRIVER_COLORS[tag] || '#35C8E8',
          weight: 3.5,
          opacity: 0.8,
          dashArray: '7, 6',
        }).addTo(map);
        poly.bindTooltip(`${tag} (Hubballi-Dharwad Distance Matrix Path)`);
        polylinesRef.current.push(poly);
      });
    }

    // 4. FIT BOUNDS INITIAL
    if (markersRef.current.length > 0) {
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 });
    }

    // Invalidate size in case of container transitions
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 200);

    return () => clearTimeout(timer);
  }, [activeRouteId, selectedStopId, onSelectStop, routes]);

  // Handler: Fit to Route
  const handleFitRoute = () => {
    if (!mapInstanceRef.current || markersRef.current.length === 0) return;
    const bounds = L.latLngBounds();
    markersRef.current.forEach((m) => bounds.extend(m.getLatLng()));
    mapInstanceRef.current.fitBounds(bounds, { padding: [50, 50], maxZoom: 14, animate: true });
  };

  // Zoom handlers
  const handleZoomIn = () => mapInstanceRef.current?.zoomIn();
  const handleZoomOut = () => mapInstanceRef.current?.zoomOut();

  return (
    <div
      className={`mr-route-map-shell ${isFullscreen ? 'is-fullscreen' : ''} ${className}`}
      style={{ height: isFullscreen ? '100vh' : height }}
    >
      <div ref={mapContainerRef} className="mr-leaflet-map-canvas" />

      {/* TOP STATUS NOTICE OVERLAY */}
      <div className="mr-map-top-banner">
        <div className="flex items-center gap-2">
          <span className="live-dot" />
          <span className="banner-text">VERIFIED PHARMACY COORDINATES & WAREHOUSE HUB</span>
        </div>
        <span className="banner-sub">Hubballi–Dharwad, Karnataka • OpenStreetMap &amp; DAA Distance Matrix</span>
      </div>

      {/* CUSTOM MAP CONTROLS OVERLAY */}
      <div className="mr-map-custom-controls">
        <button
          type="button"
          className="map-ctrl-btn"
          onClick={handleZoomIn}
          title="Zoom In"
          aria-label="Zoom In"
        >
          <ZoomIn size={16} />
        </button>
        <button
          type="button"
          className="map-ctrl-btn"
          onClick={handleZoomOut}
          title="Zoom Out"
          aria-label="Zoom Out"
        >
          <ZoomOut size={16} />
        </button>
        <button
          type="button"
          className="map-ctrl-btn ctrl-fit"
          onClick={handleFitRoute}
          title="Fit View to All Stops & Warehouse"
          aria-label="Fit View to All Stops"
        >
          <Compass size={16} />
        </button>
        <button
          type="button"
          className="map-ctrl-btn"
          onClick={() => setIsFullscreen(!isFullscreen)}
          title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen Map'}
          aria-label="Toggle Fullscreen"
        >
          {isFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
        </button>
      </div>

      {/* MAP ROUTE COLOR LEGEND */}
      <div className="mr-map-floating-legend">
        <div className="legend-chip">
          <span className="chip-dot dot-wh" />
          <span>Warehouse (Origin/Return)</span>
        </div>
        <div className="legend-chip">
          <span className="chip-dot" style={{ background: DRIVER_COLORS['RT-HUB-01'] }} />
          <span>RT-HUB-01 (Cargo Auto)</span>
        </div>
        <div className="legend-chip">
          <span className="chip-dot" style={{ background: DRIVER_COLORS['RT-HUB-02'] }} />
          <span>RT-HUB-02 (Mini Tempo)</span>
        </div>
        <div className="legend-chip">
          <span className="chip-dot" style={{ background: DRIVER_COLORS['RT-DHW-03'] }} />
          <span>RT-DHW-03 (Delivery Truck)</span>
        </div>
      </div>

      {/* FLOATING STOP INFORMATION PANEL */}
      {showStopPanel && activeStopInfo && (
        <div className="mr-map-stop-info-panel animate-fade-in">
          <div className="flex items-start justify-between mb-2">
            <div>
              <span className="info-panel-tag">
                {activeStopInfo.isWarehouse ? 'CENTRAL WAREHOUSE' : `STOP ${activeStopInfo.stopNum} • ${activeStopInfo.routeTag}`}
              </span>
              <h4 className="info-panel-title">{activeStopInfo.title}</h4>
              <span className="info-panel-sub">{activeStopInfo.subtitle}</span>
            </div>
            <button
              type="button"
              className="info-panel-close"
              onClick={() => setActiveStopInfo(null)}
              aria-label="Close Stop Info"
            >
              <X size={15} />
            </button>
          </div>

          <p className="info-panel-address">{activeStopInfo.address}</p>

          <div className="info-panel-grid">
            {activeStopInfo.isWarehouse ? (
              <>
                <div className="info-grid-item">
                  <span className="lbl">OPERATING SHIFT:</span>
                  <strong>{activeStopInfo.hours}</strong>
                </div>
                <div className="info-grid-item">
                  <span className="lbl">HUBBALLI COORDINATES:</span>
                  <strong className="text-cyan">{activeStopInfo.coords}</strong>
                </div>
              </>
            ) : (
              <>
                <div className="info-grid-item">
                  <span className="lbl">TIME WINDOW:</span>
                  <strong className="text-cyan">{activeStopInfo.window}</strong>
                </div>
                <div className="info-grid-item">
                  <span className="lbl">ACTIVE CONSIGNMENTS:</span>
                  <strong className="text-success">{activeStopInfo.ordersCount} Orders</strong>
                </div>
              </>
            )}
          </div>

          <div className="info-panel-footer">
            <span className="contact-text">
              Contact: {activeStopInfo.contact} ({activeStopInfo.phone})
            </span>
            <a href={`tel:${activeStopInfo.phone}`} className="contact-link">
              <Phone size={12} /> Call
            </a>
          </div>
        </div>
      )}
    </div>
  );
};

export default RouteMap;

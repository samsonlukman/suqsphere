import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Expert } from '@/lib/types';
import { formatDistanceKm } from '@/hooks/useGeolocation';

import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

// Fix default marker icons in Vite bundles.
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

const userIcon = new L.DivIcon({
  className: 'experts-map-user-pin',
  html: '<div style="width:14px;height:14px;border-radius:50%;background:#2563eb;border:3px solid white;box-shadow:0 1px 4px rgba(0,0,0,.35)"></div>',
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

function FitBounds({ experts, userCoords }: { experts: Expert[]; userCoords?: { lat: number; lng: number } | null }) {
  const map = useMap();
  useEffect(() => {
    const points: [number, number][] = [];
    if (userCoords) points.push([userCoords.lat, userCoords.lng]);
    experts.forEach((e) => {
      if (e.latitude != null && e.longitude != null) {
        points.push([e.latitude, e.longitude]);
      }
    });
    if (points.length === 0) return;
    if (points.length === 1) {
      map.setView(points[0], 12);
      return;
    }
    map.fitBounds(L.latLngBounds(points), { padding: [40, 40], maxZoom: 13 });
  }, [experts, userCoords, map]);
  return null;
}

interface ExpertsMapProps {
  experts: Expert[];
  userCoords?: { lat: number; lng: number } | null;
  className?: string;
}

export function ExpertsMap({ experts, userCoords, className }: ExpertsMapProps) {
  const mappable = experts.filter((e) => e.latitude != null && e.longitude != null);
  const defaultCenter: [number, number] = userCoords
    ? [userCoords.lat, userCoords.lng]
    : mappable.length
      ? [mappable[0].latitude!, mappable[0].longitude!]
      : [6.5244, 3.3792]; // Lagos fallback

  return (
    <div className={className}>
      <MapContainer
        center={defaultCenter}
        zoom={11}
        scrollWheelZoom
        className="h-[420px] md:h-[520px] w-full rounded-xl border z-0"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBounds experts={mappable} userCoords={userCoords} />
        {userCoords && (
          <Marker position={[userCoords.lat, userCoords.lng]} icon={userIcon}>
            <Popup>You are here</Popup>
          </Marker>
        )}
        {mappable.map((expert) => (
          <Marker
            key={expert.id}
            position={[expert.latitude!, expert.longitude!]}
          >
            <Popup>
              <div className="text-sm space-y-1 min-w-[140px]">
                <p className="font-semibold">{expert.name}</p>
                <p className="text-muted-foreground">{expert.categoryName}</p>
                {expert.distanceKm != null && (
                  <p className="text-primary font-medium">{formatDistanceKm(expert.distanceKm)}</p>
                )}
                <Link to={`/experts/${expert.id}`} className="text-primary underline text-xs">
                  View profile
                </Link>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}

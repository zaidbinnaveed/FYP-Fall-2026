export function roundCoord(value: number): string {
  return (Math.round(value * 100) / 100).toFixed(2);
}

export function mapsUrl(query: string): string {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query).replace(/%20/g, '+')}`;
}

export function nearbyOncologyUrl(lat: string, lng: string): string {
  return `https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+${lat},${lng}`;
}

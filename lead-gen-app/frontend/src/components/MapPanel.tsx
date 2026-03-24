import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

interface Lead {
  id: number
  name: string
  address: string
  phone: string
  score: number
  category: string
  latitude: number | null
  longitude: number | null
}

function MapPanel({ leads }: { leads: Lead[] }) {
  const mapRef = useRef<HTMLDivElement>(null)
  const mapInstanceRef = useRef<L.Map | null>(null)
  const markersRef = useRef<L.LayerGroup | null>(null)

  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return

    const map = L.map(mapRef.current).setView([39.8283, -98.5795], 4)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)

    markersRef.current = L.layerGroup().addTo(map)
    mapInstanceRef.current = map

    return () => {
      map.remove()
      mapInstanceRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!markersRef.current) return

    markersRef.current.clearLayers()

    const geoLeads = leads.filter(l => l.latitude && l.longitude)

    geoLeads.forEach(lead => {
      const color = lead.category === 'Green' ? '#22c55e'
        : lead.category === 'Yellow' ? '#eab308'
        : lead.category === 'Red' ? '#ef4444'
        : '#6b7280'

      const marker = L.circleMarker([lead.latitude!, lead.longitude!], {
        radius: 6,
        fillColor: color,
        color: '#fff',
        weight: 1,
        fillOpacity: 0.8,
      })

      marker.bindPopup(`
        <strong>${lead.name}</strong><br/>
        Score: ${lead.score} (${lead.category})<br/>
        ${lead.phone ? `Phone: ${lead.phone}<br/>` : ''}
        ${lead.address || ''}
      `)

      markersRef.current!.addLayer(marker)
    })

    // Fit bounds if we have leads
    if (geoLeads.length > 0 && mapInstanceRef.current) {
      const bounds = L.latLngBounds(
        geoLeads.map(l => [l.latitude!, l.longitude!] as [number, number])
      )
      mapInstanceRef.current.fitBounds(bounds, { padding: [50, 50] })
    }
  }, [leads])

  return (
    <div className="map-panel">
      <div className="map-legend">
        <span className="legend-item"><span className="legend-dot green" /> Green</span>
        <span className="legend-item"><span className="legend-dot yellow" /> Yellow</span>
        <span className="legend-item"><span className="legend-dot red" /> Red</span>
        <span className="legend-item"><span className="legend-dot gray" /> Searching</span>
      </div>
      <div ref={mapRef} className="map-container" />
    </div>
  )
}

export default MapPanel

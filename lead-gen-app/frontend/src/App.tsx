import React, { useState, useEffect, useCallback } from 'react'
import { io, Socket } from 'socket.io-client'
import StatsBar from './components/StatsBar'
import LeadTable from './components/LeadTable'
import ChatPanel from './components/ChatPanel'
import MapPanel from './components/MapPanel'
import CampaignPanel from './components/CampaignPanel'
import NotificationBar from './components/NotificationBar'
import './styles.css'

const API_URL = '/api'

interface Stats {
  total_leads: number
  green: number
  yellow: number
  red: number
  searching: number
  active_campaigns: number
  scraping_active: boolean
  active_scrapers: number
}

interface Notification {
  id: number
  type: string
  message: string
}

interface Lead {
  id: number
  name: string
  address: string
  phone: string
  email: string
  score: number
  category: string
  source: string
  area_code: string
  service_type: string
  latitude: number | null
  longitude: number | null
  verified: boolean
  notes: string
  campaign_id: number | null
  created_at: string
}

type TabType = 'leads' | 'map' | 'campaigns'

function App() {
  const [stats, setStats] = useState<Stats>({
    total_leads: 0, green: 0, yellow: 0, red: 0, searching: 0,
    active_campaigns: 0, scraping_active: false, active_scrapers: 0,
  })
  const [leads, setLeads] = useState<Lead[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [socket, setSocket] = useState<Socket | null>(null)
  const [activeTab, setActiveTab] = useState<TabType>('leads')
  const [notifCounter, setNotifCounter] = useState(0)

  // Connect WebSocket
  useEffect(() => {
    const s = io(window.location.origin, { transports: ['websocket', 'polling'] })

    s.on('connect', () => {
      console.log('WebSocket connected')
    })

    s.on('notification', (data: { type: string; message: string }) => {
      setNotifCounter(prev => prev + 1)
      setNotifications(prev => [
        { id: Date.now(), type: data.type, message: data.message },
        ...prev.slice(0, 19),
      ])
    })

    s.on('scraping_update', () => {
      fetchStats()
      fetchLeads()
    })

    s.on('new_lead', () => {
      fetchLeads()
    })

    setSocket(s)
    return () => { s.disconnect() }
  }, [])

  const fetchStats = useCallback(() => {
    fetch(`${API_URL}/stats`)
      .then(r => r.json())
      .then(setStats)
      .catch(console.error)
  }, [])

  const fetchLeads = useCallback(() => {
    fetch(`${API_URL}/leads?per_page=100`)
      .then(r => r.json())
      .then(data => setLeads(data.leads || []))
      .catch(console.error)
  }, [])

  // Poll stats
  useEffect(() => {
    fetchStats()
    fetchLeads()
    const interval = setInterval(fetchStats, 5000)
    return () => clearInterval(interval)
  }, [fetchStats, fetchLeads])

  const dismissNotification = (id: number) => {
    setNotifications(prev => prev.filter(n => n.id !== id))
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1 className="app-title">ARKHAN Lead Generation</h1>
        <div className="header-status">
          {stats.scraping_active && (
            <span className="status-badge active">
              Scraping ({stats.active_scrapers} active)
            </span>
          )}
        </div>
      </header>

      <StatsBar stats={stats} />

      <NotificationBar
        notifications={notifications}
        onDismiss={dismissNotification}
      />

      <div className="main-content">
        <div className="content-area">
          <div className="tab-bar">
            <button
              className={`tab ${activeTab === 'leads' ? 'active' : ''}`}
              onClick={() => setActiveTab('leads')}
            >
              Leads ({stats.total_leads})
            </button>
            <button
              className={`tab ${activeTab === 'map' ? 'active' : ''}`}
              onClick={() => setActiveTab('map')}
            >
              Map
            </button>
            <button
              className={`tab ${activeTab === 'campaigns' ? 'active' : ''}`}
              onClick={() => setActiveTab('campaigns')}
            >
              Campaigns ({stats.active_campaigns})
            </button>
          </div>

          <div className="tab-content">
            {activeTab === 'leads' && <LeadTable leads={leads} onRefresh={fetchLeads} />}
            {activeTab === 'map' && <MapPanel leads={leads} />}
            {activeTab === 'campaigns' && <CampaignPanel />}
          </div>
        </div>

        <div className="chat-sidebar">
          <ChatPanel socket={socket} />
        </div>
      </div>
    </div>
  )
}

export default App

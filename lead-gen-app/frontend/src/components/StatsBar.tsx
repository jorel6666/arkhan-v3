import React from 'react'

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

function StatsBar({ stats }: { stats: Stats }) {
  return (
    <div className="stats-bar">
      <div className="stat-card total">
        <div className="stat-number">{stats.total_leads}</div>
        <div className="stat-label">Total Leads</div>
      </div>
      <div className="stat-card green">
        <div className="stat-number">{stats.green}</div>
        <div className="stat-label">Green (75-100)</div>
      </div>
      <div className="stat-card yellow">
        <div className="stat-number">{stats.yellow}</div>
        <div className="stat-label">Yellow (50-74)</div>
      </div>
      <div className="stat-card red">
        <div className="stat-number">{stats.red}</div>
        <div className="stat-label">Red (25-49)</div>
      </div>
      <div className="stat-card searching">
        <div className="stat-number">{stats.searching}</div>
        <div className="stat-label">Searching (0-24)</div>
      </div>
    </div>
  )
}

export default StatsBar

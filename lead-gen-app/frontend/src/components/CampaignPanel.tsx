import React, { useState, useEffect } from 'react'

interface Campaign {
  id: number
  name: string
  area_codes: string
  service_type: string
  status: string
  target_leads: number
  leads_found: number
  green_leads: number
  created_at: string
}

function CampaignPanel() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({
    name: '',
    area_codes: '',
    service_type: 'Solar',
    target_leads: 1000,
  })

  const fetchCampaigns = () => {
    fetch('/api/campaigns')
      .then(r => r.json())
      .then(data => setCampaigns(data.campaigns || []))
      .catch(console.error)
  }

  useEffect(() => { fetchCampaigns() }, [])

  const createCampaign = () => {
    fetch('/api/campaigns', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    })
      .then(r => r.json())
      .then(() => {
        fetchCampaigns()
        setShowForm(false)
        setForm({ name: '', area_codes: '', service_type: 'Solar', target_leads: 1000 })
      })
      .catch(console.error)
  }

  const startCampaign = (id: number, areaCodes: string, serviceType: string) => {
    fetch('/api/scraping/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        area_codes: areaCodes,
        service_type: serviceType,
      }),
    }).catch(console.error)

    fetch(`/api/campaigns/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'active' }),
    }).then(() => fetchCampaigns()).catch(console.error)
  }

  const getStatusClass = (status: string) => {
    switch (status) {
      case 'active': return 'status-active'
      case 'completed': return 'status-completed'
      case 'paused': return 'status-paused'
      default: return 'status-created'
    }
  }

  return (
    <div className="campaign-panel">
      <div className="panel-header">
        <h3>Campaigns</h3>
        <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? 'Cancel' : '+ New Campaign'}
        </button>
      </div>

      {showForm && (
        <div className="campaign-form">
          <input
            type="text"
            placeholder="Campaign name"
            value={form.name}
            onChange={e => setForm({ ...form, name: e.target.value })}
            className="form-input"
          />
          <input
            type="text"
            placeholder="Area codes (comma-separated, e.g. 305,212,415)"
            value={form.area_codes}
            onChange={e => setForm({ ...form, area_codes: e.target.value })}
            className="form-input"
          />
          <select
            value={form.service_type}
            onChange={e => setForm({ ...form, service_type: e.target.value })}
            className="form-input"
          >
            <option value="Solar">Solar</option>
            <option value="Roofing">Roofing</option>
            <option value="HVAC">HVAC</option>
            <option value="Plumbing">Plumbing</option>
            <option value="Electrical">Electrical</option>
            <option value="Construction">Construction</option>
            <option value="Landscaping">Landscaping</option>
          </select>
          <input
            type="number"
            placeholder="Target leads"
            value={form.target_leads}
            onChange={e => setForm({ ...form, target_leads: parseInt(e.target.value) || 1000 })}
            className="form-input"
          />
          <button className="btn btn-primary" onClick={createCampaign}>
            Create Campaign
          </button>
        </div>
      )}

      <div className="campaign-list">
        {campaigns.length === 0 ? (
          <div className="empty-state">No campaigns yet. Create one to get started.</div>
        ) : (
          campaigns.map(c => (
            <div key={c.id} className="campaign-card">
              <div className="campaign-info">
                <h4>{c.name || `Campaign #${c.id}`}</h4>
                <div className="campaign-meta">
                  <span className={`status-badge ${getStatusClass(c.status)}`}>
                    {c.status}
                  </span>
                  <span>Areas: {c.area_codes || 'None'}</span>
                  <span>Type: {c.service_type}</span>
                </div>
                <div className="campaign-stats">
                  <span>Found: {c.leads_found} / {c.target_leads}</span>
                  <span>Green: {c.green_leads}</span>
                </div>
              </div>
              {c.status === 'created' && (
                <button
                  className="btn btn-primary"
                  onClick={() => startCampaign(c.id, c.area_codes, c.service_type)}
                >
                  Start
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default CampaignPanel

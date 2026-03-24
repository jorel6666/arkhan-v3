import React, { useState } from 'react'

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

function LeadTable({ leads, onRefresh }: { leads: Lead[]; onRefresh: () => void }) {
  const [filter, setFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('all')

  const filtered = leads.filter(lead => {
    const matchesSearch = !filter ||
      lead.name.toLowerCase().includes(filter.toLowerCase()) ||
      lead.address.toLowerCase().includes(filter.toLowerCase()) ||
      lead.phone.includes(filter)

    const matchesCategory = categoryFilter === 'all' || lead.category === categoryFilter

    return matchesSearch && matchesCategory
  })

  const getCategoryClass = (category: string) => {
    switch (category) {
      case 'Green': return 'cat-green'
      case 'Yellow': return 'cat-yellow'
      case 'Red': return 'cat-red'
      default: return 'cat-searching'
    }
  }

  return (
    <div className="lead-table-container">
      <div className="table-controls">
        <input
          type="text"
          placeholder="Search leads..."
          value={filter}
          onChange={e => setFilter(e.target.value)}
          className="search-input"
        />
        <select
          value={categoryFilter}
          onChange={e => setCategoryFilter(e.target.value)}
          className="filter-select"
        >
          <option value="all">All Categories</option>
          <option value="Green">Green (75-100)</option>
          <option value="Yellow">Yellow (50-74)</option>
          <option value="Red">Red (25-49)</option>
          <option value="Searching">Searching (0-24)</option>
        </select>
        <button onClick={onRefresh} className="btn btn-secondary">Refresh</button>
      </div>

      <div className="table-wrapper">
        <table className="lead-table">
          <thead>
            <tr>
              <th>Score</th>
              <th>Category</th>
              <th>Name</th>
              <th>Phone</th>
              <th>Address</th>
              <th>Source</th>
              <th>Area</th>
              <th>Type</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={8} className="empty-state">
                  No leads found. Start a scraping session from the Chat panel.
                </td>
              </tr>
            ) : (
              filtered.map(lead => (
                <tr key={lead.id}>
                  <td className="score-cell">
                    <span className={`score-badge ${getCategoryClass(lead.category)}`}>
                      {lead.score}
                    </span>
                  </td>
                  <td>
                    <span className={`category-badge ${getCategoryClass(lead.category)}`}>
                      {lead.category}
                    </span>
                  </td>
                  <td>{lead.name}</td>
                  <td>{lead.phone || '-'}</td>
                  <td className="address-cell">{lead.address || '-'}</td>
                  <td>{lead.source}</td>
                  <td>{lead.area_code}</td>
                  <td>{lead.service_type}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      <div className="table-footer">
        Showing {filtered.length} of {leads.length} leads
      </div>
    </div>
  )
}

export default LeadTable

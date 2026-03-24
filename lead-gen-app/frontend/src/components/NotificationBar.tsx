import React from 'react'

interface Notification {
  id: number
  type: string
  message: string
}

function NotificationBar({
  notifications,
  onDismiss,
}: {
  notifications: Notification[]
  onDismiss: (id: number) => void
}) {
  if (notifications.length === 0) return null

  return (
    <div className="notification-bar">
      {notifications.slice(0, 3).map(n => (
        <div key={n.id} className={`notification ${n.type}`}>
          <span className="notif-message">{n.message}</span>
          <button className="notif-dismiss" onClick={() => onDismiss(n.id)}>
            x
          </button>
        </div>
      ))}
    </div>
  )
}

export default NotificationBar

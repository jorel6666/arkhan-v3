import React, { useState, useRef, useEffect } from 'react'
import { Socket } from 'socket.io-client'

interface ChatMessage {
  id: number
  text: string
  type: 'user' | 'bot'
}

function ChatPanel({ socket }: { socket: Socket | null }) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 0,
      text: 'ARKHAN Command Center ready.\nType "help" for available commands.',
      type: 'bot',
    },
  ])
  const [input, setInput] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!socket) return

    const handleResponse = (data: { message: string; type: string }) => {
      setMessages(prev => [
        ...prev,
        { id: Date.now(), text: data.message, type: 'bot' },
      ])
    }

    socket.on('chat_response', handleResponse)
    return () => { socket.off('chat_response', handleResponse) }
  }, [socket])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = () => {
    const text = input.trim()
    if (!text) return

    setMessages(prev => [...prev, { id: Date.now(), text, type: 'user' }])
    setInput('')

    if (socket?.connected) {
      socket.emit('message', { message: text })
    } else {
      // Fallback to REST API
      fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      })
        .then(r => r.json())
        .then(data => {
          setMessages(prev => [
            ...prev,
            { id: Date.now(), text: data.response, type: 'bot' },
          ])
        })
        .catch(() => {
          setMessages(prev => [
            ...prev,
            { id: Date.now(), text: 'Error: Could not reach server', type: 'bot' },
          ])
        })
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div className="chat-panel">
      <div className="chat-header">
        <h3>Command Center</h3>
        <span className={`connection-dot ${socket?.connected ? 'connected' : 'disconnected'}`} />
      </div>
      <div className="chat-messages">
        {messages.map(msg => (
          <div key={msg.id} className={`chat-msg ${msg.type}`}>
            <pre className="msg-text">{msg.text}</pre>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>
      <div className="chat-input-area">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder='Type command (e.g. "start 305 Solar")'
          className="chat-input"
        />
        <button onClick={sendMessage} className="btn btn-primary">
          Send
        </button>
      </div>
    </div>
  )
}

export default ChatPanel

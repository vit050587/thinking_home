import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadPlan } from '../api'
import './UploadPage.css'

const IS_DEMO = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1'

export default function UploadPage() {
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('Моя квартира')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragOver, setDragOver] = useState(false)

  const handleFile = (f: File) => {
    const validTypes = ['image/jpeg', 'image/png', 'application/pdf']
    if (!validTypes.includes(f.type)) {
      setError('Поддерживаются только JPEG, PNG и PDF')
      return
    }
    setError('')
    setFile(f)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    if (e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0])
    }
  }

  const handleSubmit = async () => {
    if (!file && !IS_DEMO) {
      setError('Выберите файл планировки')
      return
    }
    setLoading(true)
    setError('')
    try {
      const project = await uploadPlan(file || new File([], 'demo.jpg'), title)
      navigate(`/questions/${project.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка загрузки')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="upload-page">
      <header className="upload-header">
        <div className="container">
          <div className="logo" onClick={() => navigate('/')}>
            <div className="logo-icon">✦</div>
            <span>SmartPlan AI</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {IS_DEMO && <span className="demo-badge">Демо</span>}
            <div className="step-indicator">
              <span className="step active">1. План</span>
              <span className="step">2. Вопросы</span>
              <span className="step">3. Смета</span>
            </div>
          </div>
        </div>
      </header>

      <div className="container upload-content">
        <h1>Загрузите план квартиры</h1>
        <p className="subtitle">
          Поддерживаются JPEG, PNG или PDF. ИИ распознает комнаты, окна и площадь.
        </p>

        {IS_DEMO && (
          <div className="demo-notice">
            <strong>🎯 Демо-режим</strong> — можно пропустить загрузку файла и сразу перейти к вопросам
          </div>
        )}

        <div
          className={`dropzone ${dragOver ? 'dragover' : ''} ${file ? 'has-file' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,application/pdf"
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
            style={{ display: 'none' }}
          />
          {file ? (
            <div className="file-info">
              <div className="file-icon">📄</div>
              <div>
                <div className="file-name">{file.name}</div>
                <div className="file-size">{(file.size / 1024).toFixed(0)} КБ</div>
              </div>
              <button
                className="btn-text"
                onClick={(e) => { e.stopPropagation(); setFile(null) }}
              >
                Заменить
              </button>
            </div>
          ) : (
            <div className="dropzone-content">
              <div className="dropzone-icon">📁</div>
              <div className="dropzone-text">
                Перетащите файл сюда или нажмите для выбора
              </div>
              <div className="dropzone-hint">JPEG, PNG, PDF — до 10 МБ</div>
            </div>
          )}
        </div>

        <div className="form-group">
          <label>Название проекта</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Например: Двушка на Ленина"
          />
        </div>

        {error && <div className="error-message">{error}</div>}

        <button
          className="btn-primary btn-large"
          onClick={handleSubmit}
          disabled={loading}
        >
          {loading ? 'Анализируем план...' : 'Продолжить →'}
        </button>

        {loading && (
          <div className="loading-info">
            <div className="spinner"></div>
            <p>ИИ распознаёт комнаты, окна и площадь...</p>
          </div>
        )}
      </div>
    </div>
  )
}
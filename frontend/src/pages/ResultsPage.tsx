import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { generatePackages, getProject, selectPackage, formatPrice, type PackageResult, type Project } from '../api'
import './ResultsPage.css'

const IS_DEMO = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1'

export default function ResultsPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const navigate = useNavigate()
  const [project, setProject] = useState<Project | null>(null)
  const [packages, setPackages] = useState<PackageResult[]>([])
  const [selectedPkg, setSelectedPkg] = useState<string | null>(null)
  const [activePkg, setActivePkg] = useState<string>('base')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    loadData()
  }, [projectId])

  const loadData = async () => {
    if (!projectId) return
    setLoading(true)
    try {
      const p = await getProject(Number(projectId))
      setProject(p)
      const pkgs = await generatePackages(Number(projectId))
      setPackages(pkgs.packages)
      setSelectedPkg(p.selected_package)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка загрузки')
    } finally {
      setLoading(false)
    }
  }

  const handleSelectPackage = async (pkgName: string) => {
    try {
      await selectPackage(Number(projectId), pkgName)
      setSelectedPkg(pkgName)
    } catch (err) {
      console.error(err)
    }
  }

  const activeData = packages.find(p => p.package_name === activePkg)
  const pkgColors: Record<string, string> = {
    base: 'base-color',
    comfort: 'comfort-color',
    premium: 'premium-color',
  }

  if (loading) {
    return (
      <div className="results-page">
        <div className="loading-screen">
          <div className="spinner"></div>
          <h2>ИИ анализирует ваш план...</h2>
          <p>Подбираем оборудование, считаем смету и создаём сценарии</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="results-page">
        <div className="container error-screen">
          <div className="error-icon">⚠️</div>
          <h2>Что-то пошло не так</h2>
          <p>{error}</p>
          <button className="btn-primary" onClick={() => navigate('/upload')}>
            Попробовать снова
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="results-page">
      <header className="results-header">
        <div className="container">
          <div className="logo" onClick={() => navigate('/')}>
            <div className="logo-icon">✦</div>
            <span>SmartPlan AI</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {IS_DEMO && <span className="demo-badge">Демо</span>}
            <div className="step-indicator">
              <span className="step done">1. План</span>
              <span className="step done">2. Вопросы</span>
              <span className="step active">3. Смета</span>
            </div>
          </div>
        </div>
      </header>

      <div className="container results-content">
        <div className="results-header-section">
          <div>
            <h1>Ваша смета готова</h1>
            <p className="subtitle">
              {project?.title} · {project?.rooms.length} комнат · {project?.total_area} м²
            </p>
          </div>
          <div className="project-summary">
            {project?.rooms.map((room, i) => (
              <span key={i} className="room-tag">{room.name}</span>
            ))}
          </div>
        </div>

        {/* Package selector tabs */}
        <div className="package-tabs">
          {packages.map(pkg => (
            <button
              key={pkg.package_name}
              className={`package-tab ${activePkg === pkg.package_name ? 'active' : ''} ${pkgColors[pkg.package_name]}`}
              onClick={() => setActivePkg(pkg.package_name)}
            >
              <div className="tab-title">{pkg.package_title}</div>
              <div className="tab-price">{formatPrice(pkg.total_price)}</div>
            </button>
          ))}
        </div>

        {/* Active package detail */}
        {activeData && (
          <div className="package-detail">
            <div className="package-header">
              <div className="package-title-section">
                <h2>{activeData.package_title}</h2>
                <div className="package-total">
                  <span className="total-label">Итого:</span>
                  <span className="total-price">{formatPrice(activeData.total_price)}</span>
                </div>
              </div>
              <button
                className={`btn-select ${selectedPkg === activeData.package_name ? 'selected' : ''}`}
                onClick={() => handleSelectPackage(activeData.package_name)}
              >
                {selectedPkg === activeData.package_name ? '✓ Выбран' : 'Выбрать этот пакет'}
              </button>
            </div>

            {/* Room by room breakdown */}
            <div className="rooms-breakdown">
              <h3>Оборудование по комнатам</h3>
              {activeData.rooms_data.map((room, i) => (
                <div key={i} className="room-card">
                  <div className="room-header">
                    <div className="room-name">{room.room_name}</div>
                    <div className="room-total">{formatPrice(room.room_total)}</div>
                  </div>
                  <div className="devices-list">
                    {room.devices.map((device, j) => (
                      <div key={j} className="device-item">
                        <div className="device-info">
                          <div className="device-name">{device.name}</div>
                          <div className="device-desc">{device.description}</div>
                        </div>
                        <div className="device-qty">×{device.quantity}</div>
                        <div className="device-price">{formatPrice(device.price * device.quantity)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* Scenarios */}
            <div className="scenarios-section">
              <h3>Сценарии (бесплатно)</h3>
              <div className="scenarios-grid">
                {activeData.scenarios.map((scenario, i) => (
                  <div key={i} className="scenario-card">
                    <div className="scenario-icon">✦</div>
                    <div className="scenario-name">{scenario.name}</div>
                    <div className="scenario-desc">{scenario.description}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* All packages comparison */}
        <div className="comparison-section">
          <h3>Сравнение всех пакетов</h3>
          <div className="comparison-grid">
            {packages.map(pkg => (
              <div
                key={pkg.package_name}
                className={`comparison-card ${selectedPkg === pkg.package_name ? 'selected' : ''}`}
                onClick={() => {
                  setActivePkg(pkg.package_name)
                  handleSelectPackage(pkg.package_name)
                }}
              >
                <div className="comparison-header">
                  <div className={`comparison-badge ${pkgColors[pkg.package_name]}`}>
                    {pkg.package_name === 'base' ? 'Старт' : pkg.package_name === 'comfort' ? 'Оптимальный' : 'Максимум'}
                  </div>
                  <h4>{pkg.package_title}</h4>
                  <div className="comparison-price">{formatPrice(pkg.total_price)}</div>
                </div>
                <div className="comparison-body">
                  <div className="comparison-stat">
                    <span className="stat-value">{pkg.rooms_data.length}</span>
                    <span className="stat-label">комнат с оборудованием</span>
                  </div>
                  <div className="comparison-stat">
                    <span className="stat-value">{pkg.scenarios.length}</span>
                    <span className="stat-label">сценариев</span>
                  </div>
                  <div className="comparison-stat">
                    <span className="stat-value">
                      {pkg.rooms_data.reduce((sum, r) => sum + r.devices.length, 0)}
                    </span>
                    <span className="stat-label">устройств</span>
                  </div>
                </div>
                <button
                  className={`btn-select-sm ${selectedPkg === pkg.package_name ? 'selected' : ''}`}
                  onClick={(e) => {
                    e.stopPropagation()
                    handleSelectPackage(pkg.package_name)
                  }}
                >
                  {selectedPkg === pkg.package_name ? '✓ Выбран' : 'Выбрать'}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* CTA */}
        <div className="results-cta">
          <h3>Готовы воплотить проект?</h3>
          <p>
            Получите полный PDF-отчёт на 30 страниц со схемами монтажа и ссылками на покупку
          </p>
          <div className="cta-buttons">
            <button className="btn-primary btn-large">
              Скачать PDF-отчёт (15 000 ₽)
            </button>
            <button className="btn-secondary">
              Отправить на почту бесплатно
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
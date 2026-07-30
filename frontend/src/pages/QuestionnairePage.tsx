import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { submitQuestions, AVAILABLE_DEVICE_CATEGORIES, type QuestionnaireData } from '../api'
import './QuestionnairePage.css'

export default function QuestionnairePage() {
  const { projectId } = useParams<{ projectId: string }>()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)

  const [data, setData] = useState<QuestionnaireData>({
    residents: 2,
    has_children: false,
    has_elderly: false,
    internet_provider: '',
    voice_control: true,
    budget_level: 'comfort',
    selected_devices: [],
  })

  const update = (field: keyof QuestionnaireData, value: any) => {
    setData(prev => ({ ...prev, [field]: value }))
  }

  const toggleDevice = (key: string) => {
    setData(prev => ({
      ...prev,
      selected_devices: prev.selected_devices.includes(key)
        ? prev.selected_devices.filter(k => k !== key)
        : [...prev.selected_devices, key],
    }))
  }

  const handleSubmit = async () => {
    setLoading(true)
    try {
      await submitQuestions(Number(projectId), data)
      navigate(`/results/${projectId}`)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="questions-page">
      <header className="questions-header">
        <div className="container">
          <div className="logo" onClick={() => navigate('/')}>
            <div className="logo-icon">✦</div>
            <span>SmartPlan AI</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div className="step-indicator">
              <span className="step done">1. План</span>
              <span className="step active">2. Вопросы</span>
              <span className="step">3. Смета</span>
            </div>
          </div>
        </div>
      </header>

      <div className="container questions-content">
        <h1>5 вопросов — и смета готова</h1>
        <p className="subtitle">Персонализируем подбор оборудования под ваш образ жизни</p>

        <div className="questions-list">
          {/* Q1: Сколько человек */}
          <div className="question-card">
            <div className="question-number">1</div>
            <div className="question-body">
              <h3>Сколько человек живёт в квартире?</h3>
              <div className="options-row">
                {[1, 2, 3, 4, 5].map(n => (
                  <button
                    key={n}
                    className={`option-btn ${data.residents === n ? 'selected' : ''}`}
                    onClick={() => update('residents', n)}
                  >
                    {n}{n === 5 ? '+' : ''}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Q2: Дети / пожилые */}
          <div className="question-card">
            <div className="question-number">2</div>
            <div className="question-body">
              <h3>Есть ли в семье дети или пожилые?</h3>
              <div className="checkbox-group">
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={data.has_children}
                    onChange={e => update('has_children', e.target.checked)}
                  />
                  <span>Есть дети</span>
                </label>
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={data.has_elderly}
                    onChange={e => update('has_elderly', e.target.checked)}
                  />
                  <span>Есть пожилые люди</span>
                </label>
              </div>
              {data.has_children && (
                <p className="hint">→ Добавим датчики безопасности и камеры с распознаванием</p>
              )}
              {data.has_elderly && (
                <p className="hint">→ Добавим распознавание падений и экстренные уведомления</p>
              )}
            </div>
          </div>

          {/* Q3: Провайдер */}
          <div className="question-card">
            <div className="question-number">3</div>
            <div className="question-body">
              <h3>Интернет-провайдер</h3>
              <select
                value={data.internet_provider}
                onChange={e => update('internet_provider', e.target.value)}
              >
                <option value="">Не знаю / другой</option>
                <option value="Ростелеком">Ростелеком</option>
                <option value="МТС">МТС</option>
                <option value="Билайн">Билайн</option>
                <option value="Дом.ru">Дом.ru</option>
                <option value="МГТС">МГТС</option>
                <option value="ЭР-Телеком">ЭР-Телеком</option>
              </select>
            </div>
          </div>

          {/* Q4: Голосовое управление */}
          <div className="question-card">
            <div className="question-number">4</div>
            <div className="question-body">
              <h3>Хотите управлять голосом?</h3>
              <div className="toggle-group">
                <button
                  className={`toggle-btn ${data.voice_control ? 'selected' : ''}`}
                  onClick={() => update('voice_control', true)}
                >
                  Да, через Алису
                </button>
                <button
                  className={`toggle-btn ${!data.voice_control ? 'selected' : ''}`}
                  onClick={() => update('voice_control', false)}
                >
                  Только с телефона
                </button>
              </div>
            </div>
          </div>

          {/* Q5: Бюджет */}
          <div className="question-card">
            <div className="question-number">5</div>
            <div className="question-body">
              <h3>Бюджетные предпочтения</h3>
              <div className="budget-options">
                <button
                  className={`budget-btn ${data.budget_level === 'economy' ? 'selected' : ''}`}
                  onClick={() => update('budget_level', 'economy')}
                >
                  <span className="budget-title">Эконом</span>
                  <span className="budget-desc">до 100 тыс ₽</span>
                </button>
                <button
                  className={`budget-btn ${data.budget_level === 'comfort' ? 'selected' : ''}`}
                  onClick={() => update('budget_level', 'comfort')}
                >
                  <span className="budget-title">Комфорт</span>
                  <span className="budget-desc">100-400 тыс ₽</span>
                </button>
                <button
                  className={`budget-btn ${data.budget_level === 'premium' ? 'selected' : ''}`}
                  onClick={() => update('budget_level', 'premium')}
                >
                  <span className="budget-title">Премиум</span>
                  <span className="budget-desc">от 400 тыс ₽</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* ════════════════════════════════════════════════════════════
            ВЫБОР УСТРОЙСТВ УМНОГО ДОМА (новый блок)
            ════════════════════════════════════════════════════════════ */}
        <div className="devices-section">
          <h2 className="section-title">
            Что хотите автоматизировать? <span className="subtitle-sm">(необязательно)</span>
          </h2>
          <p className="section-desc">
            Выберите элементы умного дома, которые вам нужны. 
            Если ничего не выберете — сервис подберёт всё сам.
            Если выберете часть — они будут во всех пакетах, а остальное сервис добавит сам.
          </p>
          <div className="devices-grid">
            {Object.entries(AVAILABLE_DEVICE_CATEGORIES).map(([key, label]) => {
              const isSelected = data.selected_devices.includes(key)
              return (
                <button
                  key={key}
                  className={`device-card ${isSelected ? 'selected' : ''}`}
                  onClick={() => toggleDevice(key)}
                >
                  <div className="device-check">
                    {isSelected ? '✓' : '+'}
                  </div>
                  <span className="device-label">{label}</span>
                </button>
              )
            })}
          </div>
          {data.selected_devices.length === 0 && (
            <p className="auto-select-hint">
              🤖 Сервис сам подберёт всё оборудование на основе вашего плана и ответов
            </p>
          )}
          {data.selected_devices.length > 0 && (
            <p className="manual-select-hint">
              ✅ Выбранные элементы будут добавлены во все пакеты. Остальное сервис подберёт сам.
            </p>
          )}
        </div>

        <button
          className="btn-primary btn-large"
          onClick={handleSubmit}
          disabled={loading}
        >
          {loading ? 'Генерируем смету...' : 'Получить 3 сметы →'}
        </button>
      </div>
    </div>
  )
}
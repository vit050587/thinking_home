import { useNavigate } from 'react-router-dom'
import './LandingPage.css'

export default function LandingPage() {
  const navigate = useNavigate()

  return (
    <div className="landing">
      <header className="landing-header">
        <div className="container">
          <div className="logo">
            <div className="logo-icon">✦</div>
            <span>SmartPlan AI</span>
          </div>
          <nav className="landing-nav">
            <a href="#how-it-works" onClick={(e) => { e.preventDefault(); document.getElementById('how-it-works')?.scrollIntoView({ behavior: 'smooth' }); }}>Как это работает</a>
            <a href="#packages" onClick={(e) => { e.preventDefault(); document.getElementById('packages')?.scrollIntoView({ behavior: 'smooth' }); }}>Пакеты</a>
            <a href="#pricing" onClick={(e) => { e.preventDefault(); document.getElementById('pricing')?.scrollIntoView({ behavior: 'smooth' }); }}>Цены</a>
          </nav>
        </div>
      </header>

      <section className="hero-section">
        <div className="container">
          <div className="hero-content">
            <div className="hero-badge">
              <span className="badge-dot"></span>
              ИИ-планировщик умного дома
            </div>
            <h1>
              Загрузите план квартиры —
              <br />
              <span className="gradient-text">получите смету за 1 минуту</span>
            </h1>
            <p className="hero-subtitle">
              3 готовых сценария умного дома с точными ценами, списком оборудования
              и схемой монтажа. Никаких консультантов и скрытых платежей.
            </p>
            <div className="hero-stats">
              <div className="stat">
                <span className="stat-number">3</span>
                <span className="stat-label">пакета на выбор</span>
              </div>
              <div className="stat">
                <span className="stat-number">50+</span>
                <span className="stat-label">устройств в каталоге</span>
              </div>
              <div className="stat">
                <span className="stat-number">5 мин</span>
                <span className="stat-label">на весь расчёт</span>
              </div>
            </div>
            <button
              className="btn-primary btn-large"
              onClick={() => navigate('/upload')}
            >
              Попробовать бесплатно →
            </button>
          </div>
          <div className="hero-visual">
            <div className="visual-card">
              <div className="floor-plan-mock">
                <div className="room living-room">
                  <span>Гостиная</span>
                  <div className="device-dot" style={{ top: '20%', left: '30%' }}></div>
                  <div className="device-dot" style={{ top: '60%', left: '70%' }}></div>
                </div>
                <div className="room bedroom">
                  <span>Спальня</span>
                  <div className="device-dot" style={{ top: '30%', left: '50%' }}></div>
                </div>
                <div className="room kitchen">
                  <span>Кухня</span>
                  <div className="device-dot" style={{ top: '40%', left: '40%' }}></div>
                </div>
                <div className="room bathroom">
                  <span>Санузел</span>
                </div>
                <div className="room hallway">
                  <span>Прихожая</span>
                  <div className="device-dot" style={{ top: '50%', left: '50%' }}></div>
                </div>
              </div>
              <div className="visual-label">Ваш план → умный дом</div>
            </div>
          </div>
        </div>
      </section>

      <section className="how-it-works" id="how-it-works">
        <div className="container">
          <h2 className="section-title">
            Как это <span className="gradient-text">работает</span>
          </h2>
          <div className="steps">
            <div className="step">
              <div className="step-number">1</div>
              <h3>Загрузите план</h3>
              <p>Фото планировки, JPEG или PDF. ИИ сам распознает комнаты и окна.</p>
            </div>
            <div className="step-arrow">→</div>
            <div className="step">
              <div className="step-number">2</div>
              <h3>Ответьте на 5 вопросов</h3>
              <p>Сколько человек, есть ли дети, какой бюджет — это займёт 30 секунд.</p>
            </div>
            <div className="step-arrow">→</div>
            <div className="step">
              <div className="step-number">3</div>
              <h3>Получите 3 сметы</h3>
              <p>Базовый, Комфорт или Премиум — с ценами, сценариями и ссылками на покупку.</p>
            </div>
          </div>
        </div>
      </section>

      <section className="packages-preview" id="packages">
        <div className="container">
          <h2 className="section-title">
            Выберите свой <span className="gradient-text">пакет</span>
          </h2>
          <div className="package-cards">
            <div className="package-card base">
              <div className="package-badge">Старт</div>
              <h3>Базовый Уют</h3>
              <div className="package-price">от 50 000 ₽</div>
              <ul>
                <li>Умные лампочки и датчики</li>
                <li>Голосовое управление</li>
                <li>Датчик протечки воды</li>
                <li>2 сценария</li>
                <li>Монтаж своими руками</li>
              </ul>
            </div>
            <div className="package-card comfort featured">
              <div className="package-badge">Популярное</div>
              <h3>Комфорт+</h3>
              <div className="package-price">от 200 000 ₽</div>
              <ul>
                <li>Всё из Базового</li>
                <li>Умные шторы</li>
                <li>Камеры с ИИ-распознаванием</li>
                <li>CO2-датчики + климат</li>
                <li>Адаптивный свет</li>
                <li>Выезд инженера</li>
              </ul>
            </div>
            <div className="package-card premium">
              <div className="package-badge">Премиум</div>
              <h3>Премиум AI-дом</h3>
              <div className="package-price">от 600 000 ₽</div>
              <ul>
                <li>Всё из Комфорт+</li>
                <li>ИИ-предиктор</li>
                <li>Энергоменеджмент</li>
                <li>Мультирум-аудио</li>
                <li>Распознавание падений</li>
                <li>Монтаж под ключ</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      <section className="cta-section" id="pricing">
        <div className="container">
          <h2>Готовы узнать стоимость вашего умного дома?</h2>
          <p>Это бесплатно и займёт 5 минут</p>
          <button
            className="btn-primary btn-large"
            onClick={() => navigate('/upload')}
          >
            Загрузить план квартиры →
          </button>
        </div>
      </section>

      <footer className="landing-footer">
        <div className="container">
          <p>© 2026 SmartPlan AI — ваш ИИ-планировщик умного дома</p>
        </div>
      </footer>
    </div>
  )
}
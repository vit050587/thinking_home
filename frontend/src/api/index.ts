const API_BASE = 'http://localhost:8000/api';

// ─── Типы ───────────────────────────────────────────────────
export interface Project {
  id: number;
  title: string;
  image_path: string | null;
  rooms: Room[];
  total_area: number;
  residents: number;
  budget_level: string;
  selected_package: string | null;
  selected_devices: string[];
  created_at: string;
}

export interface Room {
  name: string;
  area: number;
  type: string;
  windows: number;
  doors: number;
}

export interface DeviceItem {
  name: string;
  description: string;
  price: number;
  quantity: number;
}

export interface RoomPackage {
  room_name: string;
  devices: DeviceItem[];
  room_total: number;
  is_service?: boolean;
}

export interface ScenarioItem {
  name: string;
  description: string;
}

export interface PackageResult {
  id: number;
  package_name: string;
  package_title: string;
  total_price: number;
  rooms_data: RoomPackage[];
  scenarios: ScenarioItem[];
}

export interface PackagesResponse {
  project_id: number;
  packages: PackageResult[];
}

export interface QuestionnaireData {
  residents: number;
  has_children: boolean;
  has_elderly: boolean;
  internet_provider: string;
  voice_control: boolean;
  budget_level: string;
  selected_devices: string[];
}

// ─── Доступные категории устройств для выбора пользователем ──
export const AVAILABLE_DEVICE_CATEGORIES: Record<string, string> = {
  lighting: 'Умное освещение',
  voice_control: 'Голосовое управление',
  security_cameras: 'Камеры видеонаблюдения',
  water_leak: 'Датчики протечки воды',
  smoke_detector: 'Датчики дыма',
  smart_sockets: 'Умные розетки',
  curtain_control: 'Управление шторами',
  climate_control: 'Климат-контроль',
  multirum_audio: 'Мультирум-аудио',
  energy_management: 'Энергоменеджмент',
  ir_control: 'Управление техникой (ИК)',
  smart_locks: 'Умные замки',
};

// ─── Демо-режим ─────────────────────────────────────────────
const IS_DEMO = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1';

// Авто-демо: если бэкенд недоступен, переключаемся в демо-режим
let _autoDemo = false;
let _demoChecked = false;

async function checkBackend(): Promise<boolean> {
  if (_demoChecked) return !_autoDemo;
  try {
    const res = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(2000) });
    const ok = res.ok;
    _demoChecked = true;
    _autoDemo = !ok;
    return ok;
  } catch {
    _demoChecked = true;
    _autoDemo = true;
    return false;
  }
}

function isDemoMode(): boolean {
  return IS_DEMO || _autoDemo;
}

async function apiFetch(path: string, options?: RequestInit): Promise<Response> {
  // Проверяем бэкенд при первом запросе
  if (!_demoChecked) {
    await checkBackend();
  }
  
  if (_autoDemo) {
    throw new NetworkFallbackError('Бэкенд недоступен, используем демо-режим');
  }
  
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    signal: options?.signal ?? AbortSignal.timeout(10000),
  });
  
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Ошибка ${res.status}`);
  }
  
  return res;
}

class NetworkFallbackError extends Error {
  constructor(msg: string) {
    super(msg);
    this.name = 'NetworkFallbackError';
  }
}

// ─── API-функции ────────────────────────────────────────────
export async function uploadPlan(file: File, title: string): Promise<Project> {
  if (isDemoMode()) return getMockProject(1, title);
  try {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);
    const res = await apiFetch('/plans/upload', { method: 'POST', body: formData });
    return res.json();
  } catch (err) {
    if (err instanceof NetworkFallbackError) {
      return getMockProject(1, title);
    }
    throw new Error('Не удалось загрузить план. Проверьте, что бэкенд запущен на http://localhost:8000');
  }
}

export async function submitQuestions(projectId: number, data: QuestionnaireData): Promise<Project> {
  if (isDemoMode()) return getMockProject(projectId, 'Моя квартира', data);
  try {
    const res = await apiFetch(`/plans/${projectId}/questions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return res.json();
  } catch (err) {
    if (err instanceof NetworkFallbackError) {
      return getMockProject(projectId, 'Моя квартира', data);
    }
    throw err;
  }
}

export async function generatePackages(projectId: number): Promise<PackagesResponse> {
  if (isDemoMode()) return getMockPackages(projectId);
  try {
    const res = await apiFetch(`/packages/generate/${projectId}`, { method: 'POST' });
    return res.json();
  } catch (err) {
    if (err instanceof NetworkFallbackError) {
      return getMockPackages(projectId);
    }
    throw err;
  }
}

export async function getProject(projectId: number): Promise<Project> {
  if (isDemoMode()) return getMockProject(projectId);
  try {
    const res = await apiFetch(`/plans/${projectId}`);
    return res.json();
  } catch (err) {
    if (err instanceof NetworkFallbackError) {
      return getMockProject(projectId);
    }
    throw err;
  }
}

export async function selectPackage(projectId: number, packageName: string): Promise<void> {
  if (isDemoMode()) return;
  try {
    await apiFetch(`/packages/select/${projectId}?package_name=${packageName}`, { method: 'POST' });
  } catch {
    // Silent fail in demo fallback
  }
}

export function formatPrice(price: number): string {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(price);
}

// ─── Мок-данные для демо-режима ─────────────────────────────
function getMockProject(id: number, title = 'Моя квартира', data?: QuestionnaireData): Project {
  return {
    id,
    title,
    image_path: null,
    rooms: [
      { name: 'Прихожая', area: 4.5, type: 'entrance', windows: 0, doors: 1 },
      { name: 'Гостиная', area: 22.0, type: 'living', windows: 2, doors: 1 },
      { name: 'Кухня', area: 12.0, type: 'kitchen', windows: 1, doors: 1 },
      { name: 'Спальня', area: 16.0, type: 'bedroom', windows: 1, doors: 1 },
      { name: 'Санузел', area: 5.0, type: 'bathroom', windows: 0, doors: 1 },
    ],
    total_area: 59.5,
    residents: data?.residents ?? 2,
    budget_level: data?.budget_level ?? 'comfort',
    selected_package: 'comfort',
    selected_devices: data?.selected_devices ?? [],
    created_at: new Date().toISOString(),
  };
}

function getMockPackages(projectId: number): PackagesResponse {
  return {
    project_id: projectId,
    packages: [
      {
        id: 1,
        package_name: 'base',
        package_title: 'Базовый Уют',
        total_price: 53700,
        rooms_data: [
          {
            room_name: 'Входная зона',
            devices: [
              { name: 'Датчик движения', description: 'Автоматическое включение света', price: 1500, quantity: 1 },
              { name: 'Умная лампочка Wi-Fi', description: 'Управление со смартфона', price: 1200, quantity: 1 },
            ],
            room_total: 2700,
          },
          {
            room_name: 'Гостиная',
            devices: [
              { name: 'Умная розетка Wi-Fi', description: 'Дистанционное управление', price: 1500, quantity: 2 },
              { name: 'ИК-пульт универсальный', description: 'Управление ТВ и кондиционером', price: 2000, quantity: 1 },
              { name: 'Яндекс Станция Мини', description: 'Голосовой помощник с Алисой', price: 5000, quantity: 1 },
            ],
            room_total: 10000,
          },
          {
            room_name: 'Кухня',
            devices: [
              { name: 'Светодиодная лента RGB', description: 'Подсветка под шкафами', price: 2500, quantity: 1 },
              { name: 'Датчик протечки воды', description: 'Уведомление при протечке', price: 1200, quantity: 1 },
            ],
            room_total: 3700,
          },
          {
            room_name: 'Спальня',
            devices: [
              { name: 'Умная лампочка тёплый свет', description: 'Имитация рассвета', price: 1800, quantity: 1 },
            ],
            room_total: 1800,
          },
          {
            room_name: 'Монтажный комплект',
            devices: [
              { name: 'Монтажный комплект', description: 'Кабели, крепления, стяжки', price: 3000, quantity: 1 },
            ],
            room_total: 3000,
            is_service: true,
          },
        ],
        scenarios: [
          { name: 'Доброе утро', description: 'Плавное включение света, музыка, подъём штор' },
          { name: 'Спокойной ночи', description: 'Выключение всего света и электроприборов' },
        ],
      },
      {
        id: 2,
        package_name: 'comfort',
        package_title: 'Комфорт+',
        total_price: 215000,
        rooms_data: [
          {
            room_name: 'Входная зона',
            devices: [
              { name: 'Датчик движения', description: 'Автоматическое включение света', price: 1500, quantity: 1 },
              { name: 'Умная лампочка Wi-Fi', description: 'Управление со смартфона', price: 1200, quantity: 1 },
            ],
            room_total: 2700,
          },
          {
            room_name: 'Гостиная',
            devices: [
              { name: 'Умная розетка Wi-Fi', description: 'Дистанционное управление', price: 1500, quantity: 2 },
              { name: 'ИК-пульт универсальный', description: 'Управление ТВ и кондиционером', price: 2000, quantity: 1 },
              { name: 'Яндекс Станция Мини', description: 'Голосовой помощник с Алисой', price: 5000, quantity: 1 },
              { name: 'Электропривод для штор', description: 'Автоматическое открытие/закрытие', price: 7000, quantity: 1 },
              { name: 'Датчик CO2', description: 'Контроль качества воздуха', price: 3500, quantity: 1 },
            ],
            room_total: 20500,
          },
          {
            room_name: 'Кухня',
            devices: [
              { name: 'Светодиодная лента RGB', description: 'Подсветка под шкафами', price: 2500, quantity: 1 },
              { name: 'Датчик протечки воды', description: 'Уведомление при протечке', price: 1200, quantity: 1 },
              { name: 'Умный кран (электропривод)', description: 'Автоматически перекрывает воду', price: 5000, quantity: 1 },
            ],
            room_total: 8700,
          },
          {
            room_name: 'Спальня',
            devices: [
              { name: 'Умная лампочка тёплый свет', description: 'Имитация рассвета', price: 1800, quantity: 1 },
              { name: 'Электропривод для штор', description: 'Автоматическое открытие/закрытие', price: 7000, quantity: 1 },
              { name: 'Датчик CO2', description: 'Контроль качества воздуха', price: 3500, quantity: 1 },
            ],
            room_total: 12300,
          },
          {
            room_name: 'Система безопасности',
            devices: [
              { name: 'Камера внутренняя с ИИ', description: 'Распознавание лиц', price: 8000, quantity: 1 },
              { name: 'Датчик дыма', description: 'Обнаружение задымления', price: 2500, quantity: 1 },
            ],
            room_total: 10500,
            is_service: true,
          },
          {
            room_name: 'Санузел',
            devices: [
              { name: 'Датчик влажности для санузла', description: 'Управление вентилятором', price: 1500, quantity: 1 },
              { name: 'УФ-санитайзер', description: 'Автоматическая дезинфекция', price: 4000, quantity: 1 },
            ],
            room_total: 5500,
          },
          {
            room_name: 'Монтаж',
            devices: [
              { name: 'Выезд инженера (1 день)', description: 'Профессиональная настройка', price: 15000, quantity: 1 },
            ],
            room_total: 15000,
            is_service: true,
          },
        ],
        scenarios: [
          { name: 'Доброе утро', description: 'Плавное включение света, музыка, подъём штор' },
          { name: 'Спокойной ночи', description: 'Выключение всего света и электроприборов' },
          { name: 'Вечерний киносеанс', description: 'Шторы закрыты, свет приглушён, ТВ включён' },
          { name: 'Проветривание', description: 'Автоматическое открытие клапанов при высоком CO2' },
          { name: 'Уход из дома', description: 'Всё выключено, камеры активированы' },
        ],
      },
      {
        id: 3,
        package_name: 'premium',
        package_title: 'Премиум AI-дом',
        total_price: 612000,
        rooms_data: [
          {
            room_name: 'Входная зона',
            devices: [
              { name: 'Датчик движения', description: 'Автоматическое включение света', price: 1500, quantity: 1 },
              { name: 'Умная лампочка Wi-Fi', description: 'Управление со смартфона', price: 1200, quantity: 1 },
            ],
            room_total: 2700,
          },
          {
            room_name: 'Гостиная',
            devices: [
              { name: 'Умная розетка Wi-Fi', description: 'Дистанционное управление', price: 1500, quantity: 2 },
              { name: 'ИК-пульт универсальный', description: 'Управление ТВ и кондиционером', price: 2000, quantity: 1 },
              { name: 'Яндекс Станция Миди', description: 'Премиум колонка с Алисой', price: 15000, quantity: 1 },
              { name: 'Электропривод для штор', description: 'Автоматическое открытие/закрытие', price: 7000, quantity: 1 },
              { name: 'Датчик CO2', description: 'Контроль качества воздуха', price: 3500, quantity: 1 },
            ],
            room_total: 30500,
          },
          {
            room_name: 'Кухня',
            devices: [
              { name: 'Светодиодная лента RGB', description: 'Подсветка под шкафами', price: 2500, quantity: 1 },
              { name: 'Датчик протечки воды', description: 'Уведомление при протечке', price: 1200, quantity: 1 },
              { name: 'Умный кран (электропривод)', description: 'Автоматически перекрывает воду', price: 5000, quantity: 1 },
            ],
            room_total: 8700,
          },
          {
            room_name: 'Спальня',
            devices: [
              { name: 'Умная лампочка тёплый свет', description: 'Имитация рассвета', price: 1800, quantity: 1 },
              { name: 'Электропривод для штор', description: 'Автоматическое открытие/закрытие', price: 7000, quantity: 1 },
              { name: 'Датчик CO2', description: 'Контроль качества воздуха', price: 3500, quantity: 1 },
            ],
            room_total: 12300,
          },
          {
            room_name: 'Система безопасности',
            devices: [
              { name: 'Камера внутренняя с ИИ', description: 'Распознавание лиц', price: 8000, quantity: 2 },
              { name: 'Датчик дыма', description: 'Обнаружение задымления', price: 2500, quantity: 2 },
            ],
            room_total: 21000,
            is_service: true,
          },
          {
            room_name: 'Санузел',
            devices: [
              { name: 'Датчик влажности для санузла', description: 'Управление вентилятором', price: 1500, quantity: 1 },
              { name: 'УФ-санитайзер', description: 'Автоматическая дезинфекция', price: 4000, quantity: 1 },
            ],
            room_total: 5500,
          },
          {
            room_name: 'Беспроводные выключатели',
            devices: [
              { name: 'Беспроводной выключатель (kinetic)', description: 'Работает от нажатия, без батареек', price: 3500, quantity: 3 },
              { name: 'Zigbee-хаб (шлюз)', description: 'Центральный контроллер', price: 3000, quantity: 1 },
            ],
            room_total: 13500,
            is_service: true,
          },
          {
            room_name: 'Энергоменеджмент',
            devices: [
              { name: 'Умный счётчик электроэнергии', description: 'Мониторинг потребления', price: 5000, quantity: 1 },
              { name: 'Умное реле для бойлера', description: 'Включение по ночному тарифу', price: 2500, quantity: 1 },
            ],
            room_total: 7500,
            is_service: true,
          },
          {
            room_name: 'Мультирум-аудио',
            devices: [
              { name: 'Мультирум-усилитель (4 зоны)', description: 'Распределение аудио по комнатам', price: 25000, quantity: 1 },
              { name: 'Встраиваемый динамик (пара)', description: 'Потолочные динамики', price: 12000, quantity: 1 },
            ],
            room_total: 37000,
            is_service: true,
          },
          {
            room_name: 'Монтаж',
            devices: [
              { name: 'Выезд бригады (2 дня, под ключ)', description: 'Полный монтаж и обучение', price: 50000, quantity: 1 },
            ],
            room_total: 50000,
            is_service: true,
          },
        ],
        scenarios: [
          { name: 'Доброе утро', description: 'Плавное включение света, музыка, подъём штор' },
          { name: 'Спокойной ночи', description: 'Выключение всего света и электроприборов' },
          { name: 'Вечерний киносеанс', description: 'Шторы закрыты, свет приглушён, ТВ включён' },
          { name: 'Проветривание', description: 'Автоматическое открытие клапанов при высоком CO2' },
          { name: 'Уход из дома', description: 'Всё выключено, камеры активированы' },
          { name: 'Романтический ужин', description: 'Приглушённый свет, музыка, аромадиффузор' },
          { name: 'Детская сказка на ночь', description: 'Проектор, приглушённый свет, аудиосказка' },
        ],
      },
    ],
  };
}
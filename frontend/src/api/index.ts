const API_BASE = 'http://localhost:8000/api';

export interface Project {
  id: number;
  title: string;
  image_path: string | null;
  rooms: Room[];
  total_area: number;
  residents: number;
  budget_level: string;
  selected_package: string | null;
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
}

export async function uploadPlan(file: File, title: string): Promise<Project> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('title', title);

  const res = await fetch(`${API_BASE}/plans/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function submitQuestions(projectId: number, data: QuestionnaireData): Promise<Project> {
  const res = await fetch(`${API_BASE}/plans/${projectId}/questions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function generatePackages(projectId: number): Promise<PackagesResponse> {
  const res = await fetch(`${API_BASE}/packages/generate/${projectId}`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getProject(projectId: number): Promise<Project> {
  const res = await fetch(`${API_BASE}/plans/${projectId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function selectPackage(projectId: number, packageName: string): Promise<void> {
  const res = await fetch(`${API_BASE}/packages/select/${projectId}?package_name=${packageName}`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error(await res.text());
}

export function formatPrice(price: number): string {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(price);
}
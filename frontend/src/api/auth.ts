const API_BASE = import.meta.env.REACT_APP_API_URL || 'http://localhost:5000/KBOT/api';

export interface Business {
  id: string;
  email: string;
  business_name: string;
  website_url: string;
}

export interface AuthResponse {
  token: string;
  business: Business;
}

export async function signup(email: string, password: string, businessName: string, websiteUrl: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, business_name: businessName, website_url: websiteUrl }),
  });
  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.message || 'Signup failed');
  }
  return res.json();
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.message || 'Login failed');
  }
  return res.json();
}

export function storeToken(token: string): void {
  localStorage.setItem('kbot_token', token);
}

export function getToken(): string | null {
  return localStorage.getItem('kbot_token');
}

export function clearToken(): void {
  localStorage.removeItem('kbot_token');
}

export async function getCurrentBusiness(): Promise<Business> {
  const token = getToken();
  if (!token) throw new Error('Not authenticated');
  const res = await fetch(`${API_BASE}/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) {
    throw new Error('Failed to fetch business');
  }
  return res.json();
}

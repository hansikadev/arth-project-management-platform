export const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export function validateEmail(value) {
  if (!value?.trim()) return 'Email is required';
  if (!EMAIL_RE.test(value.trim())) return 'Enter a valid email address';
  return null;
}

export function validatePassword(value) {
  if (!value) return 'Password is required';
  if (value.length < 8) return 'Use at least 8 characters';
  if (!/[A-Za-z]/.test(value) || !/\d/.test(value)) return 'Include at least one letter and one number';
  return null;
}

export function required(value, label, min = 1) {
  if (!value || !String(value).trim()) return `${label} is required`;
  if (String(value).trim().length < min) return `${label} must be at least ${min} characters`;
  return null;
}

export const STATUSES = ['Todo', 'In Progress', 'Completed'];
export const PRIORITIES = ['High', 'Medium', 'Low'];

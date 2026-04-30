const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const NAME_PATTERN = /^[A-Za-z][A-Za-z\s.'-]*$/;
const USERNAME_PATTERN = /^[A-Za-z][A-Za-z0-9_.]*$/;
const PHONE_PATTERN = /^\d{10,15}$/;
const GENDER_OPTIONS = ["Male", "Female", "Other"];

export function cleanText(value) {
  return String(value ?? "").trim();
}

export function normalizePhone(value) {
  const rawValue = cleanText(value);
  if (!rawValue) {
    return "";
  }
  return rawValue.replace(/\D/g, "");
}

export function findFirstError(messages) {
  return messages.find(Boolean) || "";
}

export function validateFullName(value) {
  const fullName = cleanText(value);
  if (!fullName) {
    return "Full name is required.";
  }
  if (fullName.length < 3) {
    return "Full name must be at least 3 characters long.";
  }
  if (fullName.length > 120) {
    return "Full name must be 120 characters or fewer.";
  }
  if (/\d/.test(fullName)) {
    return "Full name cannot contain numbers.";
  }
  if (!NAME_PATTERN.test(fullName)) {
    return "Full name can use letters, spaces, apostrophes, dots, and hyphens only.";
  }
  return "";
}

export function validateUsername(value) {
  const username = cleanText(value).toLowerCase();
  if (!username) {
    return "Username is required.";
  }
  if (username.length < 4) {
    return "Username must be at least 4 characters long.";
  }
  if (username.length > 30) {
    return "Username must be 30 characters or fewer.";
  }
  if (!USERNAME_PATTERN.test(username)) {
    return "Username must start with a letter and use only letters, numbers, dots, or underscores.";
  }
  return "";
}

export function validatePassword(value, required = true) {
  const password = cleanText(value);
  if (!password) {
    return required ? "Password is required." : "";
  }
  if (password.length < 6) {
    return "Password must be at least 6 characters long.";
  }
  if (!/[A-Za-z]/.test(password)) {
    return "Password must include at least one letter.";
  }
  if (!/\d/.test(password)) {
    return "Password must include at least one number.";
  }
  return "";
}

export function validateEmail(value) {
  const email = cleanText(value).toLowerCase();
  if (!email) {
    return "";
  }
  if (!EMAIL_PATTERN.test(email)) {
    return "Please enter a valid email address.";
  }
  return "";
}

export function validatePhone(value) {
  const rawValue = cleanText(value);
  if (!rawValue) {
    return "";
  }
  const phone = normalizePhone(rawValue);
  if (!PHONE_PATTERN.test(phone)) {
    return "Phone number must contain 10 to 15 digits.";
  }
  return "";
}

export function validateAge(value) {
  const rawValue = cleanText(value);
  if (!rawValue) {
    return "";
  }
  const age = Number(rawValue);
  if (!Number.isInteger(age)) {
    return "Age must be a whole number.";
  }
  if (age < 0 || age > 120) {
    return "Age must be between 0 and 120.";
  }
  return "";
}

export function validateGender(value) {
  const gender = cleanText(value);
  if (!gender) {
    return "";
  }
  if (!GENDER_OPTIONS.includes(gender)) {
    return "Please choose Male, Female, or Other.";
  }
  return "";
}

export function validateDepartment(value) {
  if (!cleanText(value)) {
    return "Please choose a department.";
  }
  return "";
}

export function validateExperienceYears(value) {
  const rawValue = cleanText(value);
  if (!rawValue) {
    return "";
  }
  const years = Number(rawValue);
  if (!Number.isInteger(years)) {
    return "Experience years must be a whole number.";
  }
  if (years < 0 || years > 60) {
    return "Experience years must be between 0 and 60.";
  }
  return "";
}

export function validateDateTimePair(dateValue, timeValue, label = "Date and time") {
  if (!cleanText(dateValue) || !cleanText(timeValue)) {
    return `${label} is required.`;
  }
  return "";
}

export function validateTextLength(label, value, maxLength, required = false) {
  const text = cleanText(value);
  if (!text) {
    return required ? `${label} is required.` : "";
  }
  if (text.length > maxLength) {
    return `${label} must be ${maxLength} characters or fewer.`;
  }
  return "";
}

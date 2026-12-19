/**
 * Utility functions for validating email addresses and Vietnamese phone numbers.
 */

/**
 * Validates an email address format.
 * @param email - The email string to validate.
 * @returns true if valid, false otherwise.
 */
export function isValidEmail(email: string): boolean {
  if (!email || typeof email !== 'string') return false;
  // Standard robust email regex
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email.trim());
}

/**
 * Validates a Vietnamese phone number format.
 * Supports formats starting with 0 or +84, followed by valid carrier prefixes (3, 5, 7, 8, 9) and 8 digits.
 * @param phone - The phone number string to validate.
 * @returns true if valid, false otherwise.
 */
export function isValidVietnamesePhoneNumber(phone: string): boolean {
  if (!phone || typeof phone !== 'string') return false;
  
  // Remove spaces, hyphens, and parentheses
  const cleaned = phone.replace(/[\s\-\(\)]/g, '');
  
  // Vietnamese phone regex:
  // Starts with 0 or +84, followed by valid mobile/landline prefixes (3, 5, 7, 8, 9) + 8 digits (total 10 digits after 0/+84)
  const vnPhoneRegex = /^(?:\+84|0)(?:3[2-9]|5[2689]|7[06-9]|8[1-9]|9[0-46-9])\d{7}$/;
  
  return vnPhoneRegex.test(cleaned);
}

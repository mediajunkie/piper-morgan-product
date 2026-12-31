// G43: Form Validation System
// Provides real-time validation feedback and error prevention
// Validates required fields, value ranges, and custom constraints
// WCAG 2.2 AA: aria-invalid, aria-describedby for error messages

const FormValidation = {
  validators: {},
  errors: {},

  /**
   * Initialize form validation for a form
   * @param {string} formId - ID of form element
   * @param {Object} rules - Validation rules: { fieldName: [validators] }
   * @param {Function} onSubmit - Callback when validation succeeds
   */
  init(formId, rules = {}, onSubmit = null) {
    const form = document.getElementById(formId);
    if (!form) return;

    FormValidation.validators[formId] = rules;
    FormValidation.errors[formId] = {};

    // Add real-time validation for each field
    Object.keys(rules).forEach((fieldName) => {
      const field = form.querySelector(`[name="${fieldName}"]`);
      if (!field) return;

      // Validate on blur and input
      field.addEventListener('blur', () => FormValidation.validateField(formId, fieldName));
      field.addEventListener('input', () => FormValidation.validateField(formId, fieldName));
      field.addEventListener('change', () => FormValidation.validateField(formId, fieldName));
    });

    // Prevent default submit if validation fails
    if (form.onsubmit === null) {
      form.addEventListener('submit', (e) => {
        if (!FormValidation.validateForm(formId)) {
          e.preventDefault();
          return false;
        }
        if (onSubmit) {
          e.preventDefault();
          onSubmit();
        }
      });
    }
  },

  /**
   * Validate a single field
   * @param {string} formId - ID of form
   * @param {string} fieldName - Name of field to validate
   * @returns {boolean} - True if valid
   */
  validateField(formId, fieldName) {
    const form = document.getElementById(formId);
    if (!form) return true;

    const field = form.querySelector(`[name="${fieldName}"]`);
    if (!field) return true;

    const rules = FormValidation.validators[formId]?.[fieldName] || [];
    let error = null;

    // Run each validator
    for (const validator of rules) {
      error = validator(field);
      if (error) break;
    }

    // Update field state
    FormValidation.setFieldError(field, error);
    FormValidation.errors[formId][fieldName] = error;

    return !error;
  },

  /**
   * Validate entire form
   * @param {string} formId - ID of form
   * @returns {boolean} - True if all fields valid
   */
  validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;

    let isValid = true;
    Object.keys(FormValidation.validators[formId] || {}).forEach((fieldName) => {
      if (!FormValidation.validateField(formId, fieldName)) {
        isValid = false;
      }
    });

    return isValid;
  },

  /**
   * Display/clear error message for a field
   * @param {Element} field - Input field
   * @param {string|null} error - Error message or null if valid
   */
  setFieldError(field, error) {
    const fieldContainer = field.closest('.preference-section') || field.parentElement;
    let errorEl = fieldContainer?.querySelector('.error-message');

    if (error) {
      // Set invalid state
      field.setAttribute('aria-invalid', 'true');

      // Create error message if doesn't exist
      if (!errorEl) {
        errorEl = document.createElement('div');
        errorEl.className = 'error-message';
        errorEl.setAttribute('role', 'alert');
        field.parentElement.appendChild(errorEl);
      }

      errorEl.textContent = error;
      errorEl.style.display = 'block';
      field.setAttribute('aria-describedby', `error-${field.name}`);
    } else {
      // Clear invalid state
      field.setAttribute('aria-invalid', 'false');
      if (errorEl) {
        errorEl.style.display = 'none';
        errorEl.textContent = '';
      }
      field.removeAttribute('aria-describedby');
    }
  },

  /**
   * Get all validation errors for a form
   * @param {string} formId - ID of form
   * @returns {Object} - Errors by field name
   */
  getErrors(formId) {
    return FormValidation.errors[formId] || {};
  },

  /**
   * Clear all errors for a form
   * @param {string} formId - ID of form
   */
  clearErrors(formId) {
    const form = document.getElementById(formId);
    if (!form) return;

    const errorEls = form.querySelectorAll('.error-message');
    errorEls.forEach((el) => {
      el.style.display = 'none';
      el.textContent = '';
    });

    const fields = form.querySelectorAll('[aria-invalid]');
    fields.forEach((field) => {
      field.setAttribute('aria-invalid', 'false');
      field.removeAttribute('aria-describedby');
    });

    FormValidation.errors[formId] = {};
  },
};

// Built-in validators
// Consciousness Pattern (#643): Clear, not charming. Remove coldness without adding personality.
// - Use "needs" instead of "required"
// - Be specific about what's wrong
// - No blame language, no emojis, no "oops"
const Validators = {
  /**
   * Require field to have a value
   * #643: "X is required" → "We need your X"
   */
  required: () => (field) => {
    const value = field.value?.trim();
    if (!value && field.type !== 'radio' && field.type !== 'checkbox') {
      const fieldName = field.name.replace(/_/g, ' ');
      return `We need your ${fieldName} to continue`;
    }
    return null;
  },

  /**
   * Require at least one radio button selected
   */
  requiredRadio: (groupName) => (field) => {
    if (field.type !== 'radio') return null;
    const group = document.querySelector(`input[name="${groupName}"]:checked`);
    // Issue 2930 (CXO, mail 01MB6J81H343FD678Q4J6SPPN6): one fixed sentence. The old
    // one built a noun from the group's name and read "Please select a action".
    return group ? null : 'Please choose one of the options.';
  },

  /**
   * Validate email format
   * #643: Clear and specific
   */
  email: () => (field) => {
    const value = field.value?.trim();
    if (!value) return null;
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(value) ? null : 'Please enter a valid email address';
  },

  /**
   * Validate minimum value
   * #643: "Minimum value is X" → "Value needs to be at least X"
   */
  min: (minValue) => (field) => {
    const value = parseFloat(field.value);
    return value >= minValue ? null : `Value needs to be at least ${minValue}`;
  },

  /**
   * Validate maximum value
   * #643: "Maximum value is X" → "Value can't exceed X"
   */
  max: (maxValue) => (field) => {
    const value = parseFloat(field.value);
    return value <= maxValue ? null : `Value can't exceed ${maxValue}`;
  },

  /**
   * Validate string length
   * #643: "Minimum X characters required" → "Needs at least X characters"
   */
  minLength: (length) => (field) => {
    const value = field.value?.trim();
    return value && value.length >= length ? null : `Needs at least ${length} characters`;
  },

  /**
   * Custom validator function
   */
  custom: (validatorFn, message) => (field) => {
    return validatorFn(field.value) ? null : message;
  },
};

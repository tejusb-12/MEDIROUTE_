import React, { forwardRef } from 'react';
import './forms.css';

export const FormInput = forwardRef(({
  label,
  id,
  type = 'text',
  placeholder,
  value,
  onChange,
  error,
  hint,
  icon: Icon,
  disabled = false,
  required = false,
  className = '',
  ...props
}, ref) => {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

  return (
    <div className={`mr-form-group ${error ? 'has-error' : ''} ${className}`}>
      {label && (
        <label htmlFor={inputId} className="mr-form-label">
          {label} {required && <span className="mr-required">*</span>}
        </label>
      )}
      <div className="mr-input-wrapper">
        {Icon && <Icon size={16} className="mr-input-icon" />}
        <input
          ref={ref}
          id={inputId}
          type={type}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          disabled={disabled}
          className={`mr-input ${Icon ? 'with-icon' : ''}`}
          {...props}
        />
      </div>
      {error && <span className="mr-input-error">{error}</span>}
      {hint && !error && <span className="mr-input-hint">{hint}</span>}
    </div>
  );
});

FormInput.displayName = 'FormInput';

export const SelectField = forwardRef(({
  label,
  id,
  options = [], // [{ label: 'Option', value: '1' }]
  value,
  onChange,
  error,
  hint,
  disabled = false,
  required = false,
  className = '',
  ...props
}, ref) => {
  const selectId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

  return (
    <div className={`mr-form-group ${error ? 'has-error' : ''} ${className}`}>
      {label && (
        <label htmlFor={selectId} className="mr-form-label">
          {label} {required && <span className="mr-required">*</span>}
        </label>
      )}
      <div className="mr-select-wrapper">
        <select
          ref={ref}
          id={selectId}
          value={value}
          onChange={onChange}
          disabled={disabled}
          className="mr-select"
          {...props}
        >
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
      {error && <span className="mr-input-error">{error}</span>}
      {hint && !error && <span className="mr-input-hint">{hint}</span>}
    </div>
  );
});

SelectField.displayName = 'SelectField';

export default FormInput;


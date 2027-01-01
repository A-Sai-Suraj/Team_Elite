import { describe, expect, it } from 'vitest';
import { getErrorMessage } from './services/api';
import { cn } from './components/ui/Badges';

describe('CampusAssist Frontend Utilities', () => {
  it('merges tailwind class names cleanly', () => {
    expect(cn('px-2', 'py-1', false && 'hidden', 'px-4')).toBe('py-1 px-4');
  });

  it('extracts string detail from FastAPI error responses', () => {
    expect(getErrorMessage({ response: { data: { detail: 'Invalid token' } } })).toBe('Invalid token');
  });

  it('extracts array validation messages from FastAPI 422 responses', () => {
    expect(
      getErrorMessage({
        response: { data: { detail: [{ msg: 'field required' }, { msg: 'invalid email' }] } },
      })
    ).toBe('field required, invalid email');
  });

  it('falls back cleanly when error shape is unknown', () => {
    expect(getErrorMessage({}, 'Fallback message')).toBe('Fallback message');
  });
});

import '@testing-library/jest-dom';

Object.defineProperty(globalThis, 'ResizeObserver', {
  value: class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  },
});

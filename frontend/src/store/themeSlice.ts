import { createSlice, type PayloadAction } from '@reduxjs/toolkit';

export type ThemeMode = 'light' | 'dark';

function getInitialTheme(): ThemeMode {
  if (typeof window === 'undefined' || typeof window.localStorage?.getItem !== 'function') {
    return 'light';
  }
  const stored = window.localStorage.getItem('dbms_theme');
  return stored === 'dark' ? 'dark' : 'light';
}

export interface ThemeState {
  mode: ThemeMode;
}

const initialState: ThemeState = {
  mode: getInitialTheme(),
};

const themeSlice = createSlice({
  name: 'theme',
  initialState,
  reducers: {
    setTheme(state, action: PayloadAction<ThemeMode>) {
      state.mode = action.payload;
      if (typeof window !== 'undefined' && typeof window.localStorage?.setItem === 'function') {
        window.localStorage.setItem('dbms_theme', action.payload);
      }
    },
    toggleTheme(state) {
      const next: ThemeMode = state.mode === 'light' ? 'dark' : 'light';
      state.mode = next;
      if (typeof window !== 'undefined' && typeof window.localStorage?.setItem === 'function') {
        window.localStorage.setItem('dbms_theme', next);
      }
    },
  },
});

export const { setTheme, toggleTheme } = themeSlice.actions;
export default themeSlice.reducer;

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { User } from '../types';
import { authAPI } from '../services/api';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<boolean>;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      login: async (email: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const response = await authAPI.login({ email, password });

          if (!response.token) {
            response.token = response.access_token;
          }

          if (!response.token) {
            throw new Error('Token missing from login response');
          }

          localStorage.setItem('token', response.token);
          localStorage.setItem('user', JSON.stringify(response.user));
          set({
            user: response.user,
            token: response.token,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Login failed',
          });
          throw error;
        }
      },

      register: async (name: string, email: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const tokenData = await authAPI.register({ name, email, password });
          localStorage.setItem('token', tokenData.access_token);
          localStorage.setItem('user', JSON.stringify(tokenData.user));
          set({
            user: tokenData.user,
            token: tokenData.access_token,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Registration failed',
          });
          throw error;
        }
      },

      logout: () => {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        set({
          user: null,
          token: null,
          isAuthenticated: false,
          error: null,
        });
      },

      checkAuth: async (): Promise<boolean> => {
        // Check localStorage directly to handle initial hydration
        const token = localStorage.getItem('token') || get().token;
        if (!token) {
          set({ user: null, token: null, isAuthenticated: false });
          return false;
        }

        // Ensure axios interceptor always sees the latest token
        localStorage.setItem('token', token);
        
        try {
          const user = await authAPI.getCurrentUser();
          localStorage.setItem('user', JSON.stringify(user));
          set({ user, token, isAuthenticated: true, error: null });
          return true;
        } catch {
          get().logout();
          return false;
        }
      },

      clearError: () => {
        set({ error: null });
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
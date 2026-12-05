export const mockupMode = import.meta.env.MODE === 'mockup';

export const asterNavigationOnly = mockupMode && import.meta.env.VITE_LIVE_ASTER !== 'true';

// Address of a file in public/assets, with its version. vite.config.js fills in __VERSIONS__ and says why.
export const asset = f => `${import.meta.env.BASE_URL}assets/${f}?v=${__VERSIONS__['assets/' + f]}`;

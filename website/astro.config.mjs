import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://geoluig.github.io',
  base: '/astronomical-azimuth/',
  output: 'static',
  trailingSlash: 'always',
  devToolbar: { enabled: false },
});

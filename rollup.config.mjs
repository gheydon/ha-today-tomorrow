import nodeResolve from '@rollup/plugin-node-resolve';
import terser from '@rollup/plugin-terser';
import typescript from '@rollup/plugin-typescript';

// The bundle is served by the integration from custom_components/.../www, so
// it is committed: a release zip has to carry the built card, and someone
// installing from a checkout without Node still gets a working card.
export default {
  input: 'src/today-tomorrow-card.ts',
  output: {
    file: 'custom_components/today_tomorrow/www/today-tomorrow-card.js',
    format: 'es',
    sourcemap: false,
  },
  plugins: [
    nodeResolve(),
    typescript({ noEmitOnError: true, compilerOptions: { noEmit: false, declaration: false } }),
    terser({ format: { comments: false } }),
  ],
};

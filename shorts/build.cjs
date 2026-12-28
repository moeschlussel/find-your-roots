const fs = require('node:fs'),
  path = require('node:path');
const { styles, check } = require('./src/project.js');
const read = (file) => fs.readFileSync(path.join(__dirname, file), 'utf8');
function build() {
  const examples = Object.fromEntries(
    Object.keys(styles).map((key) => {
      const film = check(JSON.parse(read('examples/' + key + '.json')));
      if (!film.fictional || film.style !== key || film.voice || film.scenes.some((r) => r.image))
        throw Error('Examples must be fictional and contain no imported files.');
      return [key, film];
    }),
  );
  const script = ['src/project.js', 'src/draw.js']
    .map(read)
    .concat(
      'const examples = ' + JSON.stringify(examples).replaceAll('<', '\\u003c') + ';',
      read('src/editor.js'),
    )
    .join('\n');
  return read('src/editor.html').replace('/*SHORTS*/', () => script);
}
module.exports = build;
if (require.main === module) fs.writeFileSync(path.join(__dirname, 'studio.html'), build());

const fs = require('fs');

fs.mkdirSync('dist', { recursive: true });

for (const file of ['index.html', 'styles.css', 'config.js', 'app.js']) {
    fs.copyFileSync(file, `dist/${file}`);
}

console.log('Frontend preparado en dist/');

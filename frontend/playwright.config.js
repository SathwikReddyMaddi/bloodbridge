export default {
 webServer:[
 {command:process.platform==='win32'?'..\\.venv\\Scripts\\python.exe -m uvicorn config.asgi:application --app-dir ../backend --port 8011':'python -m uvicorn config.asgi:application --port 8011',url:'http://127.0.0.1:8011/api/v1/health/ready/',timeout:180000,cwd:'../backend',env:{DJANGO_SETTINGS_MODULE:'config.browser_settings'}},
 {command:'node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5191',url:'http://127.0.0.1:5191',env:{API_PORT:'8011'},timeout:180000}
 ],
 use:{channel:process.platform==='win32'?'msedge':'chrome',headless:true},testMatch:'*.spec.js',workers:1,timeout:120000,expect:{timeout:60000}}





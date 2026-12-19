export default {
 webServer:[
 {command:'..\\.venv\\Scripts\\python.exe -m uvicorn config.asgi:application --app-dir ../backend --port 8011',url:'http://127.0.0.1:8011/api/v1/health/ready/',timeout:180000,cwd:'../backend'},
 {command:'node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5191',url:'http://127.0.0.1:5191',env:{API_PORT:'8011'},timeout:180000}
 ],
 use:{channel:'msedge',headless:true},testMatch:'flow.spec.js',workers:1,timeout:120000,expect:{timeout:60000}}



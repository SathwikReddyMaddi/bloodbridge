import react from '@vitejs/plugin-react'
export default {plugins:[react()],server:{proxy:{'/api':'http://127.0.0.1:'+(process.env.API_PORT||8000),'/ws':{target:'ws://127.0.0.1:'+(process.env.API_PORT||8000),ws:true}}}}


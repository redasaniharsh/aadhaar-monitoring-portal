import { spawn } from 'child_process';

console.log("Starting Streamlit Dashboard...");

const streamlit = spawn('streamlit', ['run', 'app.py', '--server.port', '5000', '--server.address', '0.0.0.0'], {
  stdio: 'inherit',
  shell: true
});

streamlit.on('close', (code) => {
  console.log(`Streamlit exited with code ${code}`);
});

streamlit.on('error', (err) => {
  console.error('Failed to start streamlit:', err);
});

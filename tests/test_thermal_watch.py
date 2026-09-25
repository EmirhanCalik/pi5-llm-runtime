import os
import platform
import subprocess

import pytest

if platform.system() == "Windows":
    pytest.skip("Bash scripts testing not supported on Windows", allow_module_level=True)

def test_thermal_watch_temp_abort(tmp_path):
    watch_sh = os.path.join(os.path.dirname(__file__), "..", "serve", "thermal_watch.sh")
    
    mock_vcgencmd = tmp_path / "vcgencmd_mock.sh"
    mock_vcgencmd.write_text("#!/bin/bash\n"
                             "if [ \"$1\" = 'measure_temp' ]; then echo 'temp=86.0'; fi\n"
                             "if [ \"$1\" = 'get_throttled' ]; then echo 'throttled=0x0'; fi\n"
                             "exit 0\n")
    mock_vcgencmd.chmod(0o755)
    
    env = os.environ.copy()
    env["VCGENCMD_MOCK"] = str(mock_vcgencmd)
    
    # Run the script. It should exit 1 and echo abort_hard_temp
    process = subprocess.run(["bash", watch_sh], env=env, capture_output=True, text=True, check=False)
    assert process.returncode == 1
    assert "abort_hard_temp" in process.stdout

def test_thermal_watch_throttle_abort(tmp_path):
    watch_sh = os.path.join(os.path.dirname(__file__), "..", "serve", "thermal_watch.sh")
    
    mock_vcgencmd = tmp_path / "vcgencmd_mock.sh"
    mock_vcgencmd.write_text("#!/bin/bash\n"
                             "if [ \"$1\" = 'measure_temp' ]; then echo 'temp=50.0'; fi\n"
                             "if [ \"$1\" = 'get_throttled' ]; then echo 'throttled=0x50004'; fi\n"
                             "exit 0\n")
    mock_vcgencmd.chmod(0o755)
    
    env = os.environ.copy()
    env["VCGENCMD_MOCK"] = str(mock_vcgencmd)
    
    process = subprocess.run(["bash", watch_sh], env=env, capture_output=True, text=True, check=False)
    assert process.returncode == 1
    assert "abort_throttled" in process.stdout

def test_thermal_watch_sensor_error(tmp_path):
    watch_sh = os.path.join(os.path.dirname(__file__), "..", "serve", "thermal_watch.sh")
    
    mock_vcgencmd = tmp_path / "vcgencmd_mock.sh"
    mock_vcgencmd.write_text("#!/bin/bash\n"
                             "exit 1\n")
    mock_vcgencmd.chmod(0o755)
    
    env = os.environ.copy()
    env["VCGENCMD_MOCK"] = str(mock_vcgencmd)
    
    process = subprocess.run(["bash", watch_sh], env=env, capture_output=True, text=True, check=False)
    assert process.returncode == 1
    assert "sensor_error" in process.stdout

git clone https://github.com/gmanthey/Sensorgnome-display.git /opt/sensorgnome/display

cd /opt/sensorgnome/display

apt update
apt install -y python3-venv

python3 -m venv display

source display/bin/activate

pip install -r requirements.txt

cp tagdisplay.service /etc/systemd/system/

systemctl reload-daemon
systemctl enable --now tagdisplay.service
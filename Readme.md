This repository adds code for driving an i2c display on a sensorgnome station, making it possible to use it as a handheld antenna.

# Installation

Install sensorgnome on your raspberry pi following the instructions here: https://docs.motus.org/sensorgnome

After connecting the sensorgnome to the internet, ssh into your sensorgnome and execute the following:

```bash
curl -s https://raw.githubusercontent.com/gmanthey/Sensorgnome-display/refs/heads/main/install.sh | sudo bash 
```

This will ask you to enter your administrator password and proceed to install the neccessary packages, install this code into `/opt/sensorgnome/display` and create the configuration files for automatically starting it together with the rest of the sensorgnome software.

In general, don't run unvetted code off of the internet, so have a look at what is happening in [install.sh](install.sh) before you run this. 

# Configuration

After installation, you may change configuration files by editing the file `/opt/sensorgnome/display/config.json`. The values you can currently change are the i2c address of the display and the amount of rows and columns.
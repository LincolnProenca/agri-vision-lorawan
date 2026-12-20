import subprocess
import requests
import re
import sys
import time
import os

class GoProWebcam:
    def __init__(self, device_pattern=None, device=None, ip=None, resolution="1080", fov="4",bitrate="5000000", autostart=True, preview=False, crop=None):
        self.device_pattern = device_pattern
        self.device = device
        self.ip = ip
        self.resolution = resolution
        self.bitrate = bitrate
        self.fov = fov
        self.autostart = autostart
        self.preview = preview
        self.crop = crop
        self.interface_ip = None
        self.gopro_ip = None

    def discover_device(self):
        if self.device_pattern:
            print(f"Using provided device pattern {self.device_pattern}")
            command = f"ip -4 token | grep {self.device_pattern} | tail -1 | sed -e s'/token :: dev//' | sed -e 's/^[[:space:]]*//'"
        else:
            print("Guessing the GoPro's device name...")
            command = "ip -4 --oneline link | grep -v 'state DOWN' | grep -v LOOPBACK | grep -v 'NO-CARRIER' | cut -f2 -d':' | tail -1 | xargs"

        dev = subprocess.getoutput(command).strip()
        if not dev:
            print("Could not discover a device. Provide the device or the device pattern.")
            sys.exit(1)

        print(f"Discovered: {dev}.")
        self.device = dev

    def find_gopro_ip(self):
        if not self.ip:
            print(f"Using {self.device} to discover the GOPRO_IP.")
            command = f"ip -4 addr show dev {self.device} | grep -Po '(?<=inet )[\d.]+'"
            ip = subprocess.getoutput(command).strip()
            if not ip:
                print("Could not automatically discover a valid GOPRO_IP. Provide more information.")
                sys.exit(1)
            print(f"Found {ip}")
            self.ip = ip

        mangled_ip = '.'.join(self.ip.split('.')[:-1] + ['51'])
        print(f"Now using this GOPRO_IP internally: {mangled_ip}")
        self.interface_ip = mangled_ip

    def start_gopro_webcam_mode(self):
        url = f"http://{self.interface_ip}/gp/gpWebcam/START"
        querystring = {"res": self.resolution}

        try:
            response = requests.get(url, params=querystring)
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Text: {response.text}")
            if response.status_code != 200 or "error_code" in response.json():
                raise Exception("Error while starting the Webcam mode.")
            
            print("Successfully started the GoPro Webcam mode.")

        except requests.RequestException as e:
            print(f"An error occurred: {e}")
            sys.exit(1)

    def set_settings(self):
        url = f"http://{self.interface_ip}/gp/gpWebcam/SETTINGS"
        querystring = {"fov": self.fov,"bitrate":self.bitrate,}

        try:
            response = requests.get(url, params=querystring)
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Text: {response.text}")
            if response.status_code != 200 or "error_code" in response.json():
                raise Exception("Error while setting up the Webcam mode.")
            
            print("Successfully set up the GoPro.")

        except requests.RequestException as e:
            print(f"An error occurred: {e}")
            sys.exit(1)

    def start_webcam(self):
        if not self.device and not self.ip:
            self.discover_device()
        self.find_gopro_ip()
        self.start_gopro_webcam_mode()
        self.set_settings()
        self.expose_device()

    def expose_device(self):
        if self.autostart:
            print("Starting ffmpeg..")
            crop = f",crop={self.crop}" if self.crop else ""
            resolution = f"-s {self.resolution}" if self.resolution else ""
            command = (f"ffmpeg -nostdin -threads 1 -i 'udp://@0.0.0.0:8554?overrun_nonfatal=1&fifo_size=1000000' "
                       f"-f:v mpegts -fflags nobuffer -vf format='yuv420p{crop}' {resolution} "
                       f"-b:v {self.bitrate} -bufsize 1000000 -max_interleave_delta 0 "
                       f"-f v4l2 /dev/video42")
            with open(os.devnull, 'wb') as fnull:
                subprocess.Popen(command, shell=True, stdout=fnull, stderr=subprocess.STDOUT)
        elif self.preview:
            print("Starting preview..")
            self.start_preview()
        else:
            self.info_only()
            
    def stop_webcam(self):
        url = f"http://{self.interface_ip}/gp/gpWebcam/STOP"

        try:
            response = requests.get(url)
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Text: {response.text}")
            if response.status_code != 200 or "error_code" in response.json():
                raise Exception("Error while setting up the Webcam mode.")
            
            print("Successfully set up the GoPro.")

        except requests.RequestException as e:
            print(f"An error occurred: {e}")
            sys.exit(1)


    def start_preview(self):
        print("To test this try this command (vlc needs to be installed):")
        command = f"sudo -u $USER vlc -vvv --network-caching=300 --sout-x264-preset=ultrafast --sout-x264-tune=zerolatency --sout-x264-vbv-bufsize 0 --sout-transcode-threads 4 --no-audio udp://@:8554"
        subprocess.run(command, shell=True)

    def info_only(self):
        print("\n\nYou should be ready to use your GoPro on your preferred video streaming tool. Have fun!")

        print("\n\nTo use the GoPro in video conferencing software, pipe the UDP stream to a video device with this command:")
        print(f"ffmpeg -nostdin -threads 1 -i 'udp://@0.0.0.0:8554?overrun_nonfatal=1&fifo_size=1000000' -f:v mpegts -fflags nobuffer -vf format=yuv420p -f v4l2 /dev/video42")

        print("\nTo get a preview of the output in VLC you can run this command:")
        print(f"vlc -vvv --network-caching=300 --sout-x264-preset=ultrafast --sout-x264-tune=zerolatency --sout-x264-vbv-bufsize 0 --sout-x264-transcode-threads 4 --no-audio udp://@:8554")

if __name__ == "__main__":
    # Initialize GoProWebcam with desired parameters
    gopro = GoProWebcam(device_pattern=None, device=None, ip=None, resolution="480", fov="4", bitrate = "1000000", autostart=True, preview=False, crop=None)
    gopro.start_webcam()


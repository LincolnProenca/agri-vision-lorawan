import subprocess
import aiohttp
import asyncio
import re
import sys
import time
import os

class GoPro:
    def __init__(self, device_pattern=None, device=None, ip=None, resolution="12", fov="4", bitrate="5000000", autostart=True, preview=False, crop=None):
        self.device_pattern = device_pattern
        self.state = None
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
        self.endpoints = {
            "STATE": "/gopro/camera/state",
            "PRESET": "/gopro/camera/presets/set_group",
            "GET_MEDIA_LIST": "/gopro/media/list",
            "DOWNLOAD_MEDIA": "/videos/DCIM/{directory}/{filename}",
            "DELETE_MEDIA": "/gopro/media/delete/file",
            "TRIGGER_ON": "/gopro/camera/shutter/start",
            "TRIGGER_OFF": "/gopro/camera/shutter/stop",
            "USB_CONTROL": "/gopro/camera/control/wired_usb",
            "WEBCAM_START": "/gopro/webcam/start",
            "WEBCAM_STOP": "/gopro/webcam/stop",
            "WEBCAM_EXIT": "/gopro/webcam/exit"
        }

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

    async def get_state(self):
        url = self.endpoints['STATE']
        self.state = await self.make_request(url)
        print(f"GoPro state: {self.state}")

    async def make_request(self, endpoint, params=None, binary=False):
        if not self.device and not self.ip:
            self.discover_device()
        self.find_gopro_ip()

        try:
            url = f"http://{self.interface_ip}:8080{endpoint}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    print(f"Response Status Code: {response.status}")
                    if response.status != 200:
                        text = await response.text()
                        raise Exception(f"Error while making request to {endpoint}: {text}")
                    
                    if binary:
                        return await response.read()
                    else:
                        return await response.json()

        except aiohttp.ClientError as e:
            print(f"An error occurred: {e}")
            sys.exit(1)


    #MODE

    async def set_mode(self, mode):
        url = self.endpoints['PRESET']
        querystring = {"id": mode}
        await self.make_request(url, querystring)
        print(f"Successfully set the mode")

    async def enable_usb_control(self):
        await self.get_state()
        if self.state and "status" in self.state and self.state["status"].get("116") == 1:
            print("USB control is already enabled.")
            return
        url = self.endpoints['USB_CONTROL']
        querystring = {"p": 1}
        await self.make_request(url, querystring)
        print("Successfully enabled USB control.")

    async def disable_usb_control(self):
        await self.get_state()
        if self.state and "status" in self.state and self.state["status"].get("116") == 0:
            print("USB control is already disabled.")
            return
        url = self.endpoints['USB_CONTROL']
        querystring = {"p": 0}
        await self.make_request(url, querystring)
        print("Successfully disabled USB control.")

    #DOWNLOAD

    async def download_media(self, save_path="Media", delete=False, max_retries=3, retry_delay=1):
        retries = 0

        # Ensure the save path exists
        if not os.path.exists(save_path):
            os.makedirs(save_path)

        while retries < max_retries:
            try:
                # Makes the request to obtain the media list
                url = self.endpoints['GET_MEDIA_LIST']
                media_list = await self.make_request(url)

                # Checks if media is available
                if "media" in media_list and media_list["media"]:
                    media = media_list["media"][0]
                    directory = media["d"]

                    # Checks if there are files in the media
                    if "fs" in media:
                        for file_info in media["fs"]:
                            filename = file_info["n"]
                            print(f"Found file: {filename}, starting download...")

                            # Adjusted download URL
                            download_url = self.endpoints['DOWNLOAD_MEDIA'].format(directory=directory, filename=filename)

                            # Downloads the file (setting `binary=True` to receive binary content)
                            content = await self.make_request(download_url, binary=True)

                            # Saves the downloaded file locally in the specified save path
                            file_path = os.path.join(save_path, filename)
                            with open(file_path, 'wb') as f:
                                f.write(content)
                            print(f"Successfully downloaded media: {file_path}")

                            # If the `delete` parameter is True, delete the file from the camera
                            if delete:
                                print(f"Deleting file: {filename} from GoPro...")
                                delete_url = f"/gopro/media/delete/file?path={directory}/{filename}"
                                await self.make_request(delete_url)
                                print(f"Successfully deleted {filename} from GoPro.")
                    else:
                        print("No media files found in the directory.")
                else:
                    print("No media found.")
                break  # Exit the loop if the download was successful
            except Exception as e:
                if "Camera is busy" in str(e):
                    retries += 1
                    print(f"The camera is busy. Trying again in {retry_delay} seconds... (Attempt {retries}/{max_retries})")
                    await asyncio.sleep(retry_delay)
                else:
                    raise e
        else:
            print("Maximum number of attempts reached. Could not download the media.")


    #PHOTO

    async def take_photo(self):
        await self.set_mode(1001)
        await self.enable_usb_control()
        url = self.endpoints['TRIGGER_ON']
        await self.make_request(url)
        await self.disable_usb_control()
        print("Successfully took a photo.")

    #TIMELAPSE

    async def start_timelapse(self):
        await self.set_mode(1002)
        await self.enable_usb_control()
        url = self.endpoints['TRIGGER_ON']
        await self.make_request(url)
        print("Successfully started the timelapse.")

    async def stop_timelapse(self):
        url = self.endpoints['TRIGGER_OFF']
        await self.make_request(url)
        await self.disable_usb_control()
        print("Successfully stopped the timelapse.")

    #VIDEO

    async def start_video(self):
        await self.set_mode(1000)
        await self.enable_usb_control()
        url = self.endpoints['TRIGGER_ON']
        await self.make_request(url)

    async def stop_video(self):
        url = self.endpoints['TRIGGER_OFF']
        await self.make_request(url)
        await self.disable_usb_control()
        print("Successfully stopped the GoPro.")

    #WEBCAM

    async def start_webcam_req(self):
        querystring = {"res": self.resolution, "fov": self.fov, "port": "8554", "protocol": "RTSP"}
        endpoint = self.endpoints['WEBCAM_START']
        await self.make_request(endpoint, params=querystring)
        print("Successfully started the GoPro Webcam mode.")

    async def stop_webcam(self):
        url = self.endpoints['WEBCAM_STOP']
        await self.make_request(url)
        url = self.endpoints['WEBCAM_EXIT']
        await self.make_request(url)
        print("Successfully stopped the GoPro.")

    def expose_device(self):
        if self.autostart:
            print("Starting ffmpeg..")
            crop = f",crop={self.crop}" if self.crop else ""
            resolution = f"-s {self.resolution}" if self.resolution else ""
            command = (f"ffmpeg -nostdin -threads 4 -hwaccel cuda -i 'udp://@0.0.0.0:8554?overrun_nonfatal=1&fifo_size=1000000' "
                       f"-f:v mpegts -fflags nobuffer -vf format='yuv420p{crop}',scale=640:360 "
                       f"-b:v 1000k -bufsize 1000000 -max_interleave_delta 0 "
                       f"-f v4l2 /dev/video42")
            with open(os.devnull, 'wb') as fnull:
                subprocess.Popen(command, shell=True, stdout=fnull, stderr=subprocess.STDOUT)
        elif self.preview:
            print("Starting preview..")
            self.start_preview()

    def start_preview(self):
        print("To test this try this command (vlc needs to be installed):")
        command = (f"sudo -u $USER vlc -vvv --network-caching=300 --sout-x264-preset=ultrafast "
                   f"--sout-x264-tune=zerolatency --sout-x264-vbv-bufsize 0 --sout-transcode-threads 4 "
                   f"--no-audio udp://@:8554")
        subprocess.run(command, shell=True)


async def main():
    gopro = GoPro(device_pattern=None, device=None, ip=None, resolution="12", fov="4", bitrate="1000000", autostart=True, preview=False, crop=None)
    
    await gopro.start_video()
    time.sleep(5) 
    await gopro.stop_video()
    #time.sleep(5) 
    #await gopro.take_photo()
    await gopro.download_media(delete=True)


if __name__ == "__main__":
    asyncio.run(main())

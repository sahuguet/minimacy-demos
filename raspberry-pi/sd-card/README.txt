Minimacy demos for a Raspberry Pi 4 with an 800x480 HDMI panel (bare metal, no Linux)
https://github.com/sahuguet/minimacy-demos

- Connect the panel to HDMI 0 (the micro-HDMI port next to the USB-C power port).
- app.conf chooses what starts: movie.player (this image), mta.board, airport.board or strip.board.
  The boards need an Ethernet cable for live data (no Wi-Fi on bare metal); without it they run in demo mode.
- Movie player keys (USB keyboard): Space pause/play, M mute, I statistics, Q quit.
  The bare-metal image has no audio driver: the movie plays without sound.
- Statistics and errors go to the serial port (GPIO 14/15, 115200 baud).

Big Buck Bunny (media/bbb.mmov, one minute, 400x225, 8 fps): (c) 2008 Blender Foundation,
www.bigbuckbunny.org, licensed under the Creative Commons Attribution 3.0 licence.
Minimacy (minimacyRpi4.img): (c) Sylvain Huet, Ambermind, GPL-3.0, https://github.com/ambermind/minimacy
(official 2.1.6 image with its screen-mode table patched to add 800x480).
Raspberry Pi firmware: see LICENCE.broadcom.

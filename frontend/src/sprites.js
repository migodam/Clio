export const SPRITE_CONFIG = {
  idle:         { frames: 8,  fps: 8,  loop: true,  placeholder: '#7EB8F7' },
  thinking:     { frames: 6,  fps: 6,  loop: true,  placeholder: '#F7D87E' },
  talking:      { frames: 6,  fps: 8,  loop: true,  placeholder: '#7EF7A0' },
  happy:        { frames: 6,  fps: 10, loop: false, placeholder: '#F7A07E' },
  receive_file: { frames: 8,  fps: 10, loop: false, placeholder: '#C77EF7' },
  drag:         { frames: 4,  fps: 8,  loop: true,  placeholder: '#F77EAE' },
  sleep:        { frames: 6,  fps: 4,  loop: true,  placeholder: '#AEF7F0' },
  confused:     { frames: 6,  fps: 6,  loop: false, placeholder: '#F7F07E' },
}

export const STATE_PRIORITY = {
  idle: 0, sleep: 1, thinking: 2, talking: 2,
  drag: 3, happy: 4, confused: 4, receive_file: 5,
}

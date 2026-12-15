Put the song here as song.mp3 or music.mp3.
The home page player looks, in this order, for:
  static/nikiforos/audio/song.mp3
  static/nikiforos/audio/music.mp3
  static/music.mp3
  static/nikiforos/music.mp3
The player stays hidden when none of them exists.
To show the song title, edit the {% set song = ... %} line in templates/nikiforos_home.html.

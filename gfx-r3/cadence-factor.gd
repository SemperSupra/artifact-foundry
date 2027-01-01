extends SceneTree

var cases: Dictionary
var results: Dictionary = {}
var case_name: String
var sprite: AnimatedSprite2D
var tick: int
var events: Array
var initial_sample: Dictionary
var samples: Array
var start_ms: int

func _initialize() -> void:
    call_deferred("run_all")

func run_all() -> void:
    cases = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    for name in ["valid","short_long"]:
        await run_case(name)
    print("GFX09_RESULT=" + JSON.stringify({"engine":Engine.get_version_info(), "fixed_fps":Engine.get_frames_per_second(), "cases":results}))
    quit(0)

func capture() -> Dictionary:
    var tex := sprite.sprite_frames.get_frame_texture("default",sprite.frame)
    var data := tex.get_image().get_data()
    var h := HashingContext.new()
    h.start(HashingContext.HASH_SHA256)
    h.update(data)
    var anchor := tex.get_image().get_pixel(7,13).is_equal_approx(Color.WHITE)
    return {"tick":tick,"frame":sprite.frame,"sha":h.finish().hex_encode(),"anchor":anchor}

func on_frame_changed() -> void:
    events.append(capture())

func run_case(name: String) -> void:
    var c: Dictionary=cases[name]
    var raw:=FileAccess.get_file_as_bytes("res://"+c.file)
    var sf:=SpriteFrames.new()
    var nominal:=float(OS.get_cmdline_user_args()[1])
    sf.set_animation_speed("default",nominal)
    sf.set_animation_loop("default",c.loop)
    for i in range(c.ms.size()):
        var img:=Image.create_from_data(16,16,false,Image.FORMAT_RGBA8,raw.slice(i*1024,(i+1)*1024))
        sf.add_frame("default",ImageTexture.create_from_image(img),float(c.ms[i])*nominal/1000.0)
    sprite=AnimatedSprite2D.new()
    sprite.sprite_frames=sf
    root.add_child(sprite)
    tick=0
    events=[]
    samples=[]
    sprite.play("default")
    initial_sample=capture()
    sprite.frame_changed.connect(on_frame_changed)
    # process_frame emitted before nodes' internal processing. Each iteration
    # samples the animation after preceding native process step.
    var count:=int(OS.get_cmdline_user_args()[0])
    for i in range(1,count+1):
        await process_frame
        tick=i
        samples.append(capture())
    sprite.frame_changed.disconnect(on_frame_changed)
    results[name]={"initial":initial_sample,"events":events,"playing_after":sprite.is_playing(),"samples":samples,"nominal_fps":sf.get_animation_speed("default"),"configured_durations":Array(c.ms).map(func(ms): return float(ms)*nominal/1000.0),"end":capture(),"delta_s":sprite.get_process_delta_time()}
    sprite.stop()
    root.remove_child(sprite)
    sprite.free()

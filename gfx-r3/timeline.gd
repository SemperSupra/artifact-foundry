extends SceneTree
# Original synthetic data; stock native AnimationPlayer, no application code.
var tick:int
var sprite:AnimatedSprite2D
var samples:Array
var events:Array
func _initialize()->void:
    call_deferred("run_all")
func capture()->Dictionary:
    var tex:=sprite.sprite_frames.get_frame_texture("default",sprite.frame)
    var h:=HashingContext.new()
    h.start(HashingContext.HASH_SHA256)
    h.update(tex.get_image().get_data())
    return {"tick":tick,"frame":sprite.frame,"sha":h.finish().hex_encode(),"anchor":tex.get_image().get_pixel(7,13).is_equal_approx(Color.WHITE)}
func changed()->void:
    events.append(capture())
func run_all()->void:
    var cases:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    var results:Dictionary={}
    for name in ["valid","short_long","flat","swap","shift","missing","wrong_loop"]:
        results[name]=await run_case(cases[name])
    print("GFX09_TIMELINE="+JSON.stringify({"engine":Engine.get_version_info(),"cases":results}))
    quit(0)
func run_case(c:Dictionary)->Dictionary:
    var raw:=FileAccess.get_file_as_bytes("res://"+c.file)
    var sf:=SpriteFrames.new()
    for i in range(c.ms.size()):
        var img:=Image.create_from_data(16,16,false,Image.FORMAT_RGBA8,raw.slice(i*1024,(i+1)*1024))
        sf.add_frame("default",ImageTexture.create_from_image(img))
    sprite=AnimatedSprite2D.new()
    sprite.name="Sprite"
    sprite.sprite_frames=sf
    var scope:=Node.new()
    root.add_child(scope)
    scope.add_child(sprite)
    var player:=AnimationPlayer.new()
    scope.add_child(player)
    var animation:=Animation.new()
    var track:=animation.add_track(Animation.TYPE_VALUE)
    animation.track_set_path(track,NodePath("Sprite:frame"))
    animation.value_track_set_update_mode(track,Animation.UPDATE_DISCRETE)
    var ms:int=0
    for i in range(c.ms.size()):
        animation.track_insert_key(track,float(ms)/1000.0,i)
        ms+=int(c.ms[i])
    animation.length=float(ms)/1000.0
    animation.loop_mode=Animation.LOOP_LINEAR if c.loop else Animation.LOOP_NONE
    var lib:=AnimationLibrary.new()
    lib.add_animation("cycle",animation)
    player.add_animation_library("",lib)
    tick=0
    events=[]
    samples=[]
    player.play("cycle")
    player.advance(0.0)
    var start:=capture()
    sprite.frame_changed.connect(changed)
    var count:=int(OS.get_cmdline_user_args()[0])
    for i in range(1,count+1):
        await process_frame
        tick=i
        samples.append(capture())
    sprite.frame_changed.disconnect(changed)
    var out:Dictionary={"initial":start,"events":events,"samples":samples,"playing_after":player.is_playing(),"end":capture(),"delta_s":sprite.get_process_delta_time(),"length":animation.length}
    player.stop()
    root.remove_child(scope)
    scope.free()
    return out

extends SceneTree
# Read back actual GL-rendered RGBA bytes, not source textures or frame signals.
var cases: Dictionary
var out_dir: String
var count: int
var mode: String
func _initialize() -> void:
    call_deferred("run_all")
func run_all() -> void:
    var args:=OS.get_cmdline_user_args()
    count=int(args[0]); mode=args[1]; out_dir=args[2]
    cases=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    RenderingServer.set_default_clear_color(Color.BLACK)
    DirAccess.make_dir_recursive_absolute(out_dir)
    var rows:Dictionary={}
    var names=["valid","short_long"] if mode=="direct" else ["valid","short_long","flat","swap","shift","missing","wrong_loop"]
    for name in names:
        rows[name]=await run_case(name,cases[name])
    var file:=FileAccess.open(out_dir+"/engine.json", FileAccess.WRITE)
    file.store_string(JSON.stringify({"engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"device":RenderingServer.get_video_adapter_name(),"mode":mode,"cases":rows}));file.close()
    print("GFX09_RENDER="+JSON.stringify({"device":RenderingServer.get_video_adapter_name(),"renderer":RenderingServer.get_current_rendering_method(),"mode":mode,"cases":rows.size(),"ticks":count}))
    quit(0)
func capture(v:SubViewport,s:AnimatedSprite2D,raw:FileAccess,tick:int) -> Dictionary:
    var im:=v.get_texture().get_image()
    if im==null or im.get_size()!=Vector2i(16,16):
        push_error("INVALID_FRAMEBUFFER");quit(2);return {}
    im.convert(Image.FORMAT_RGBA8)
    raw.store_buffer(im.get_data())
    return {"tick":tick,"sprite_frame":s.frame,"monotonic_usec":Time.get_ticks_usec()}
func run_case(name:String,c:Dictionary) -> Dictionary:
    var v:=SubViewport.new();v.size=Vector2i(16,16);v.disable_3d=true;v.transparent_bg=false
    v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(v)
    var s:=AnimatedSprite2D.new();s.name="Sprite";s.centered=false;s.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
    v.add_child(s)
    var sf:=SpriteFrames.new();sf.set_animation_speed("default",1000.0);sf.set_animation_loop("default",c.loop)
    var pixels:=FileAccess.get_file_as_bytes("res://"+c.file)
    for i in range(c.ms.size()):
        var im:=Image.create_from_data(16,16,false,Image.FORMAT_RGBA8,pixels.slice(i*1024,(i+1)*1024))
        sf.add_frame("default",ImageTexture.create_from_image(im),float(c.ms[i]))
    s.sprite_frames=sf;s.frame=0
    var player:=AnimationPlayer.new();v.add_child(player)
    var anim:=Animation.new();var track:=anim.add_track(Animation.TYPE_VALUE)
    anim.track_set_path(track,NodePath("Sprite:frame"));anim.value_track_set_update_mode(track,Animation.UPDATE_DISCRETE)
    var ms:int=0
    for i in range(c.ms.size()):
        anim.track_insert_key(track,float(ms)/1000.0,i);ms+=int(c.ms[i])
    anim.length=float(ms)/1000.0;anim.loop_mode=Animation.LOOP_LINEAR if c.loop else Animation.LOOP_NONE
    var lib:=AnimationLibrary.new();lib.add_animation("cycle",anim);player.add_animation_library("",lib)
    # Render one static origin frame before commencing playback.
    await RenderingServer.frame_post_draw
    var raw:=FileAccess.open(out_dir+"/"+name+".rgba",FileAccess.WRITE)
    var rows:Array=[capture(v,s,raw,0)]
    if mode=="direct": s.play("default")
    else:
        player.play("cycle");player.advance(0.0)
    for n in range(1,count+1):
        await RenderingServer.frame_post_draw
        rows.append(capture(v,s,raw,n))
    raw.close()
    var result={"samples":rows,"playing_after":s.is_playing() if mode=="direct" else player.is_playing(),"delta_s":s.get_process_delta_time()}
    root.remove_child(v);v.queue_free()
    return result

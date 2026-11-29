"""Size only the 3D surface and map each pointer to the actual EGL drawable."""
from pathlib import Path

def apply(decoded):
    activity=next(decoded.rglob('com/nvidia/devtech/NvEventQueueActivity.smali'))
    descriptor='Lcom/nvidia/devtech/NvEventQueueActivity;'
    callback=activity.with_name('NvEventQueueActivity$1.smali')
    src=callback.read_text()
    i=src.index('    .line 749');j=src.index('    .line 755',i)
    assert 'SurfaceHolder;->setFixedSize' in src[i:j]
    callback.write_text(src[:i]+'''    iget-object v3, p0, Lcom/nvidia/devtech/NvEventQueueActivity$1;->this$0:Lcom/nvidia/devtech/NvEventQueueActivity;
    invoke-virtual {v3, p1}, Lcom/nvidia/devtech/NvEventQueueActivity;->hdSurface(Landroid/view/SurfaceHolder;)V

'''+src[j:])
    src=activity.read_text()
    pos=src.index('.method public onTouch(Landroid/view/View;Landroid/view/MotionEvent;)Z')
    end=src.index('.end method',pos)
    touch=src[pos:end]
    for reg,axis in [('v1','X'),('v2','Y')]:
        old=f'    float-to-int {reg}, {reg}'
        assert touch.count(old)==3
        touch=touch.replace(old,f'    invoke-direct {{p0, {reg}}}, {descriptor}->hd{axis}(F)I\n    move-result {reg}')
    src=src[:pos]+touch+src[end:]
    src+="""
.method public hdSurface(Landroid/view/SurfaceHolder;)V
    .locals 6
    invoke-virtual {p0}, Lcom/nvidia/devtech/NvEventQueueActivity;->GetSurfaceView()Landroid/view/SurfaceView;
    move-result-object v0
    invoke-virtual {v0}, Landroid/view/View;->getWidth()I
    move-result v1
    invoke-virtual {v0}, Landroid/view/View;->getHeight()I
    move-result v2
    if-lez v1, :finish
    if-lez v2, :finish
    invoke-static {v1, v2}, Ljava/lang/Math;->max(II)I
    move-result v3
    const/16 v4, 0xc80
    if-ge v3, v4, :finish
    const/16 v5, 0x5a0
    # Up to 4x pixels at 720p; 2.25x pixels at 1080p, capped at 3200 on the long side.
    if-gt v3, v5, :high
    const/high16 v5, 0x40000000
    goto :limit
    :high
    const/high16 v5, 0x3fc00000
    :limit
    int-to-float v4, v4
    int-to-float v3, v3
    div-float/2addr v4, v3
    invoke-static {v4, v5}, Ljava/lang/Math;->min(FF)F
    move-result v3
    int-to-float v1, v1
    int-to-float v2, v2
    mul-float/2addr v1, v3
    mul-float/2addr v2, v3
    invoke-static {v1}, Ljava/lang/Math;->round(F)I
    move-result v1
    invoke-static {v2}, Ljava/lang/Math;->round(F)I
    move-result v2
    invoke-interface {p1, v1, v2}, Landroid/view/SurfaceHolder;->setFixedSize(II)V
    :finish
    return-void
.end method
"""
    for axis,dim in [('X','Width'),('Y','Height')]:
        src+=f"""
.method private hd{axis}(F)I
    .locals 3
    invoke-virtual {{p0}}, {descriptor}->GetSurfaceView()Landroid/view/SurfaceView;
    move-result-object v0
    invoke-virtual {{v0}}, Landroid/view/View;->get{dim}()I
    move-result v1
    if-lez v1, :finish
    invoke-virtual {{v0}}, Landroid/view/SurfaceView;->getHolder()Landroid/view/SurfaceHolder;
    move-result-object v0
    invoke-interface {{v0}}, Landroid/view/SurfaceHolder;->getSurfaceFrame()Landroid/graphics/Rect;
    move-result-object v0
    invoke-virtual {{v0}}, Landroid/graphics/Rect;->{dim.lower()}()I
    move-result v2
    if-lez v2, :finish
    int-to-float v1, v1
    int-to-float v2, v2
    div-float/2addr v2, v1
    mul-float/2addr p1, v2
    :finish
    float-to-int v0, p1
    return v0
.end method
"""
    activity.write_text(src)

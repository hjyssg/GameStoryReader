$ErrorActionPreference='Stop'

Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Drawing.Imaging;
public class Subs {
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string cls,string title);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h,out Rectangle r);
 [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr h,ref Point p);
 [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
 [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
 static Bitmap b; static Graphics g; static byte[] raw,oldN,oldB;
 public static byte[] Name,Body;
 public static int W,H,NW,NH,White,R,G,B;
 public static double Width,Top,Bottom,Aspect,NameEnd,NameWidth,Ratio;
 public static bool Required;
 static Bitmap source;
 static Graphics grab;
 static int sw,sh,offset;
 public static int TestWidth=1920,TestHeight=1200;
 [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Rectangle rect);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 static void Init(int width,int height){
 int a=Math.Min(height,(int)(width/Aspect));
 int crop=(int)(Math.Min(width,a*1.78)*Width)/4*4;
 int band=(int)(a*(Bottom-Top));
 offset=(int)(a*(1-Top));
 if(sw==crop && sh==band)return;
 if(g!=null){g.Dispose();b.Dispose();}
 if(grab!=null){grab.Dispose();source.Dispose();grab=null;source=null;}
 sw=crop;sh=band;
 double scale=Math.Min(3.0,Math.Max(900,Math.Min(a,1440))/(double)a);
 W=Math.Max(8,(int)(sw*scale)/4*4);
 int t=Math.Max(2,(int)(sh*scale));
 NH=Math.Max(1,Math.Min(t-1,(int)(t*(NameEnd-Top)/(Bottom-Top))));
 H=t-NH;NW=Math.Max(4,(int)(W*NameWidth)/4*4);
 b=new Bitmap(W,t,PixelFormat.Format32bppRgb);g=Graphics.FromImage(b);
 if(W!=sw||t!=sh){
 source=new Bitmap(sw,sh,PixelFormat.Format32bppRgb);grab=Graphics.FromImage(source);
 g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.Bilinear;
 g.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.Half;
 }
 raw=new byte[W*t*4];Name=new byte[NW*NH*4];Body=new byte[W*H*4];Reset();
 }
 static void ExcludeOverlay(Graphics target,int x,int y){
 IntPtr overlay=FindWindow(null,"GameStoryReader.PlainSubtitle");
 Rectangle r;
 if(overlay!=IntPtr.Zero && IsWindowVisible(overlay) && GetWindowRect(overlay,out r)){
 // Win32 RECT stores right and bottom in the last two fields.
 if(r.X<x+sw && r.Y<y+sh && r.Width>x && r.Height>y)
 target.FillRectangle(Brushes.Black,r.X-x-1,r.Y-y-1,r.Width-r.X+2,r.Height-r.Y+2);
 }
 }
 // Pack binary bands for the optional Python recognizer without writing screenshots.
 public static string Pack(byte[] band){
  byte[] packed=new byte[(band.Length+31)/32];
  for(int i=0;i<band.Length;i+=4){
   if(band[i]!=0)packed[i>>5]|=(byte)(128>>((i>>2)&7));
  }
  return Convert.ToBase64String(packed);
 }
 public static void Reset(){oldN=oldB=null;}
 public static int Read(IntPtr h,int test){
 SetThreadDpiAwarenessContext((IntPtr)(-4));
 if(test>0){
 Init(TestWidth,TestHeight);Graphics canvas=grab??g;canvas.Clear(Color.FromArgb(37,50,70));
 using(var f=new Font("Microsoft YaHei",Math.Max(8,sh*.145f),FontStyle.Bold,GraphicsUnit.Pixel)){
 if(test!=2)canvas.DrawString("诺艾尔",f,Brushes.Gold,sw/2-sh*.25f,sh*.02f);
 if(test!=3)canvas.DrawString(test==4?"我还有别的工作要做。":"明天早上，我们在桥头碰面。",f,Brushes.White,sw/2-sh*1.35f,sh*.34f);
 else canvas.DrawString("Lv.90  20102/20102",f,Brushes.White,sw/2-sh*.62f,sh*.36f);
 }
 }else{
 Rectangle r;Point p=new Point();
 if(h==IntPtr.Zero||h!=GetForegroundWindow()||!GetClientRect(h,out r)||!ClientToScreen(h,ref p)||r.Width<320||r.Height<180)return -1;
 Init(r.Width,r.Height);
 int x=p.X+(r.Width-sw)/2,y=p.Y+r.Height-offset;
 Graphics target=grab??g;
 target.CopyFromScreen(x,y,0,0,new Size(sw,sh));
 ExcludeOverlay(target,x,y);
 if(h!=GetForegroundWindow())return -1;
 }
 if(source!=null)g.DrawImage(source,0,0,W,H+NH);
 var d=b.LockBits(new Rectangle(0,0,W,NH+H),ImageLockMode.ReadOnly,b.PixelFormat);
 Marshal.Copy(d.Scan0,raw,0,raw.Length);b.UnlockBits(d);
 int n=0,nd=0;
 for(int y=0,k=0;y<NH;y++){
 int start=(y*W+(W-NW)/2)*4;
 for(int j=start;j<start+NW*4;j+=4,k+=4){
 bool ink=raw[j+2]>=R&&raw[j+1]>=G&&raw[j]<=B;
 byte v=ink?(byte)0:(byte)255;
 if(ink)n++;
 if(oldN!=null&&oldN[k]!=v)nd++;
 Name[k]=Name[k+1]=Name[k+2]=v;Name[k+3]=255;
 }}
 if(Required&&(n<NW*NH/400||n>NW*NH/5)){Reset();return 0;}
 int m=0,md=0;
 // Thin glyph strokes lose brightness when resampled at low resolutions.
 int cutoff=White-Math.Min(42,Math.Max(0,(116-sh)*2/3));
 for(int j=NH*W*4,k=0;j<raw.Length;j+=4,k+=4){
 bool ink=raw[j]>=cutoff&&raw[j+1]>=cutoff&&raw[j+2]>=cutoff;
 byte v=ink?(byte)0:(byte)255;
 if(ink)m++;
 if(oldB!=null&&oldB[k]!=v)md++;
 Body[k]=Body[k+1]=Body[k+2]=v;Body[k+3]=255;
 }
 if(m<W*H/1000||m>W*H/3){oldB=null;return 0;}
 int mask=0;
 if(oldN==null||nd>Math.Max(16,n*.12)){if(oldN==null)oldN=new byte[Name.Length];Buffer.BlockCopy(Name,0,oldN,0,Name.Length);mask=1;}
 if(mask!=0||oldB==null||md>Math.Max(20,m*Ratio)){if(oldB==null)oldB=new byte[Body.Length];Buffer.BlockCopy(Body,0,oldB,0,Body.Length);mask|=2;}
 return mask==0?4:mask;
 }
}
"@
$external=$env:GSR_REC -eq '1'
if(!$external){
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]::new('zh-Hans-CN'))
if(!$engine){throw '请先安装 Windows 简体中文 OCR 语言功能 (zh-Hans-CN)'}
$await=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1})[0].MakeGenericMethod([Windows.Media.Ocr.OcrResult])
}
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$cfg=Get-Content games.json -Raw -Encoding UTF8 | ConvertFrom-Json
$c=$cfg.games.($cfg.active)
[Subs]::Width=$c.width;[Subs]::Top=$c.top;[Subs]::Bottom=$c.bottom;[Subs]::Aspect=$c.referenceAspect
[Subs]::NameEnd=$c.nameEnd;[Subs]::NameWidth=$c.nameWidth;[Subs]::White=$c.white
[Subs]::R=$c.gold[0];[Subs]::G=$c.gold[1];[Subs]::B=$c.gold[2]
[Subs]::Ratio=$c.changeRatio;[Subs]::Required=$c.requireName
function Read-TextBand([byte[]]$bytes,[int]$w,[int]$t){
 if($external){return "$w,$t,$([Subs]::Pack($bytes))"}
 $buf=[System.Runtime.InteropServices.WindowsRuntime.WindowsRuntimeBufferExtensions]::AsBuffer($bytes)
 $bmp=[Windows.Graphics.Imaging.SoftwareBitmap]::CreateCopyFromBuffer($buf,[Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,$w,$t)
 try{$res=$await.Invoke($null,@($engine.RecognizeAsync($bmp))).GetAwaiter().GetResult()}finally{$bmp.Dispose()}
 return (($res.Lines.Text -join '') -replace '\s+','')
}
$h=[IntPtr]::Zero
foreach($title in $c.titles){$h=[Subs]::FindWindow([NullString]::Value,$title);if($h.ToInt64()){break}}
$test=$env:SUBS_TEST -eq '1'
if($test -and $env:SUBS_TEST_SIZE -match '^(\d+)x(\d+)$'){
 [Subs]::TestWidth=[int]$Matches[1];[Subs]::TestHeight=[int]$Matches[2]
}
$lastVisible=$false;$frames=0;$calls=0;$names=0;$speaker='';$heartbeat=[Diagnostics.Stopwatch]::StartNew()
if(!$test -and !$h.ToInt64()){throw 'Game window not found'}
while($test -or [Subs]::IsWindow($h)){
 $mode=0
 if($test){$mode=1;if($frames -ge 10){$mode=4};if($frames -ge 20){$mode=2};if($frames -ge 30){$mode=3};if($frames -ge 40){break}}
 $mask=[Subs]::Read($h,$mode)
 if($mask -ge 0){$frames++}
 if($mask -eq 3){$speaker=Read-TextBand ([Subs]::Name) ([Subs]::NW) ([Subs]::NH);$names++}
 if($mask -eq 3 -or $mask -eq 2){
  $body=Read-TextBand ([Subs]::Body) ([Subs]::W) ([Subs]::H);$calls++
  [Console]::WriteLine("D|$speaker|$body")
  if($external){$speaker=''}
 }
 $visible=$mask -gt 0
 if($heartbeat.ElapsedMilliseconds -ge 650 -or $test -or $visible -ne $lastVisible -or $mask -eq 3 -or $mask -eq 2){
  $lastVisible=$visible
  [Console]::WriteLine("S|$mask|$frames|$calls|$names")
  $heartbeat.Restart()
 }
 if(!$test){
  if($mask -lt 0){Start-Sleep -Milliseconds 450}else{Start-Sleep -Milliseconds $c.intervalMs}
 }
}

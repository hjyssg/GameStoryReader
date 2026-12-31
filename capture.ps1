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
 static void Init(int width,int height){
 int a=Math.Min(height,(int)(width/Aspect));
 int w=(int)(Math.Min(width,a*1.78)*Width)/4*4,t=(int)(a*(Bottom-Top));
 if(w==W && H+NH==t)return;
 if(g!=null){g.Dispose();b.Dispose();}
 W=w;NH=(int)(a*(NameEnd-Top));H=t-NH;NW=(int)(W*NameWidth)/4*4;
 b=new Bitmap(w,t,PixelFormat.Format32bppRgb);g=Graphics.FromImage(b);
 raw=new byte[w*t*4];Name=new byte[NW*NH*4];Body=new byte[W*H*4];Reset();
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
 Init(1920,1200);g.Clear(Color.FromArgb(37,50,70));
 using(var f=new Font("Microsoft YaHei",28,FontStyle.Bold,GraphicsUnit.Pixel)){
 if(test!=2)g.DrawString("诺艾尔",f,Brushes.Gold,W/2-47,4);
 if(test!=3)g.DrawString(test==4?"我还有别的工作要做。":"明天早上，我们在桥头碰面。",f,Brushes.White,W/2-260,NH+9);
 else g.DrawString("Lv.90  20102/20102",f,Brushes.White,W/2-120,NH+16);
 }
 }else{
 Rectangle r;Point p=new Point();
 if(h==IntPtr.Zero||h!=GetForegroundWindow()||!GetClientRect(h,out r)||!ClientToScreen(h,ref p)||r.Width<600||r.Height<400)return -1;
 Init(r.Width,r.Height);
 g.CopyFromScreen(p.X+(r.Width-W)/2,p.Y+r.Height-(int)(Math.Min(r.Height,r.Width/Aspect)*(1-Top)),0,0,b.Size);
 if(h!=GetForegroundWindow())return -1;
 }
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
 for(int j=NH*W*4,k=0;j<raw.Length;j+=4,k+=4){
 bool ink=raw[j]>=White&&raw[j+1]>=White&&raw[j+2]>=White;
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
$frames=0;$calls=0;$names=0;$speaker='';$heartbeat=[Diagnostics.Stopwatch]::StartNew()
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
 if($heartbeat.ElapsedMilliseconds -ge 650 -or $test){
  [Console]::WriteLine("S|$mask|$frames|$calls|$names")
  $heartbeat.Restart()
 }
 if(!$test){
  if($mask -lt 0){Start-Sleep -Milliseconds 450}else{Start-Sleep -Milliseconds $c.intervalMs}
 }
}

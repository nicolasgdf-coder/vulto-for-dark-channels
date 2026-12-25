// Vulto para Windows: janela própria, ícone perto do relógio e avisos. O trabalho é feito pelo servidor.py, ligado escondido.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Vulto for Dark Channels")]
[assembly: AssemblyProduct("Vulto for Dark Channels")]
[assembly: AssemblyVersion("2.0.0.0")]

static class Programa
{
    public static readonly string Dados = Environment.GetEnvironmentVariable("VULTO_DADOS") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".vulto");
    public static readonly string Porta = Environment.GetEnvironmentVariable("VULTO_PORTA") ?? "8765";
    public static readonly string Casa = "http://127.0.0.1:" + Porta + "/";
    public static EventWaitHandle Abrir, Sair;

    [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);

    [STAThread]
    static int Main(string[] args)
    {
        bool primeiro;
        Abrir = new EventWaitHandle(false, EventResetMode.AutoReset, "Vulto-abrir-" + Porta);
        Sair = new EventWaitHandle(false, EventResetMode.AutoReset, "Vulto-sair-" + Porta);
        using (var unico = new Mutex(false, "Vulto-unico-" + Porta))
        {
            try { primeiro = unico.WaitOne(0); } catch (AbandonedMutexException) { primeiro = true; }
            if (args.Contains("--sair"))
            {
                if (!primeiro)
                {
                    Sair.Set();
                    try { if (!unico.WaitOne(20000)) return 1; } catch (AbandonedMutexException) { }
                }
                Servidor.Desligar(); // também desliga um servidor antigo, sem janela
                return 0;
            }
            if (!primeiro) { AllowSetForegroundWindow(-1); Abrir.Set(); return 0; }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Janela());
            unico.ReleaseMutex();
        }
        return 0;
    }
}

static class Servidor
{
    public static object Pedir(string rota, object corpo)
    {
        var r = (HttpWebRequest)WebRequest.Create(Programa.Casa + "api/" + rota);
        r.Proxy = null; r.Timeout = r.ReadWriteTimeout = 8000;
        r.Headers["X-Vulto"] = File.ReadAllText(Path.Combine(Programa.Dados, "painel.key")).Trim();
        var j = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        if (corpo != null)
        {
            var b = Encoding.UTF8.GetBytes(j.Serialize(corpo));
            r.Method = "POST"; r.ContentType = "application/json"; r.ContentLength = b.Length;
            using (var s = r.GetRequestStream()) s.Write(b, 0, b.Length);
        }
        using (var x = r.GetResponse()) using (var s = new StreamReader(x.GetResponseStream(), Encoding.UTF8)) return j.DeserializeObject(s.ReadToEnd());
    }

    public static bool Vivo()
    {
        try { return ((Dictionary<string, object>)Pedir("fila", null)).ContainsKey("itens"); } catch { return false; }
    }

    public static void Desligar()
    {
        if (!Vivo()) return;
        try { Pedir("desligar", new object()); } catch { }
        for (int i = 0; i < 40 && Vivo(); i++) Thread.Sleep(200);
        Thread.Sleep(400);
    }

    // Python que vem junto com o programa ou, sem ele, o instalado no Windows
    public static string Python()
    {
        var p = Path.Combine(Application.StartupPath, @"python\python.exe");
        if (File.Exists(p)) return p;
        foreach (var raiz in new[] { Registry.CurrentUser, Registry.LocalMachine })
            using (var k = raiz.OpenSubKey(@"Software\Python\PythonCore"))
                if (k != null)
                    foreach (var v in k.GetSubKeyNames().Where(x => { Version n; return Version.TryParse(x, out n) && n >= new Version(3, 12); }))
                        using (var i = k.OpenSubKey(v + @"\InstallPath"))
                        {
                            var pasta = i == null ? null : i.GetValue(null) as string;
                            if (pasta != null && File.Exists(p = Path.Combine(pasta, "python.exe"))) return p;
                        }
        return null;
    }

    public static Process Ligar()
    {
        var pasta = Path.Combine(Application.StartupPath, "programa");
        var py = Python();
        if (py == null) throw new Exception("Falta o Python 3.12 neste computador.");
        return Process.Start(new ProcessStartInfo(py, "-B servidor.py --sem-navegador --registro") { WorkingDirectory = pasta, UseShellExecute = false, CreateNoWindow = true });
    }
}

class Janela : Form
{
    static readonly Color Fundo = Color.FromArgb(21, 18, 26), Claro = Color.FromArgb(245, 241, 234);
    readonly NotifyIcon icone = new NotifyIcon();
    readonly ToolStripMenuItem pausar = new ToolStripMenuItem("Pausar produção") { Enabled = false };
    readonly Label espera = new Label { Text = "Ligando o Vulto for Dark Channels…", Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, Font = new Font("Segoe UI", 15), ForeColor = Claro };
    readonly Dictionary<int, string> antes = new Dictionary<int, string>();
    readonly List<DateTime> quedas = new List<DateTime>();
    WebView2 tela;
    Process servidor;
    bool ligada, gerando, saindo, conhecida, avisei;
    string destino = "";

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);

    public Janela()
    {
        Text = "Vulto for Dark Channels"; BackColor = Fundo; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        AutoScaleMode = AutoScaleMode.Dpi;
        float k; using (var g = CreateGraphics()) k = g.DpiX / 96f;
        var area = Screen.FromPoint(Cursor.Position).WorkingArea;
        Size = new Size(Math.Min((int)(1320 * k), area.Width), Math.Min((int)(880 * k), area.Height));
        MinimumSize = new Size(Math.Min((int)(560 * k), area.Width), Math.Min((int)(480 * k), area.Height));
        StartPosition = FormStartPosition.Manual;
        Location = new Point(area.X + (area.Width - Width) / 2, area.Y + (area.Height - Height) / 2);
        Controls.Add(espera);

        var menu = new ContextMenuStrip();
        menu.Items.Add("Abrir o Vulto for Dark Channels", null, (s, e) => Mostrar(null)).Font = new Font(menu.Font, FontStyle.Bold);
        menu.Items.Add(pausar);
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Sair", null, (s, e) => PedirSair());
        pausar.Click += async (s, e) =>
        {
            pausar.Enabled = false; bool quer = !ligada;
            try { await Task.Run(() => Servidor.Pedir("ligar", new { ligada = quer })); } catch { }
            await Olhar();
        };
        icone.Icon = Icon; icone.Text = "Vulto for Dark Channels"; icone.ContextMenuStrip = menu; icone.Visible = true;
        icone.MouseClick += (s, e) => { if (e.Button == MouseButtons.Left) Mostrar(null); };
        icone.BalloonTipClicked += (s, e) => Mostrar(destino);
        FormClosing += (s, e) =>
        {
            if (saindo || e.CloseReason == CloseReason.WindowsShutDown) return;
            e.Cancel = true; Hide();
            if (!avisei) { avisei = true; Avisar("O Vulto continua ligado", "A produção segue em segundo plano. Para abrir, pausar ou sair, use o ícone perto do relógio.", null); }
        };
        Load += async (s, e) => await Comecar();
        new Thread(Ouvir) { IsBackground = true }.Start();
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int sim = 1; DwmSetWindowAttribute(Handle, 20, ref sim, 4);
    }

    // recados de outro Vulto.exe: "abrir" (clicou no atalho de novo) ou "sair" (instalador)
    void Ouvir()
    {
        while (true)
        {
            int n = WaitHandle.WaitAny(new WaitHandle[] { Programa.Abrir, Programa.Sair });
            try { BeginInvoke((Action)(() => { if (n == 0) Mostrar(null); else Fechar(); })); } catch (InvalidOperationException) { Thread.Sleep(300); (n == 0 ? Programa.Abrir : Programa.Sair).Set(); }
        }
    }

    void Mostrar(string rota)
    {
        Show(); if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
        Activate(); SetForegroundWindow(Handle);
        if (!string.IsNullOrEmpty(rota) && tela != null && tela.CoreWebView2 != null) tela.CoreWebView2.ExecuteScriptAsync("location.hash=" + new JavaScriptSerializer().Serialize(rota));
    }

    void Avisar(string titulo, string texto, string rota)
    {
        destino = rota; icone.ShowBalloonTip(8000, titulo, texto, ToolTipIcon.None);
    }

    async Task Comecar()
    {
        try
        {
            if (!await Task.Run(() => Servidor.Vivo())) await Ligar();
            await AbrirTela();
        }
        catch (Exception x)
        {
            if (saindo) return;
            MessageBox.Show(this, "O Vulto não conseguiu ligar.\n\n" + x.Message, "Vulto for Dark Channels", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            Fechar(); return;
        }
        while (!saindo) { await Olhar(); await Task.Delay(4000); }
    }

    async Task Ligar()
    {
        Directory.CreateDirectory(Programa.Dados);
        servidor = Servidor.Ligar();
        for (int i = 0; i < 100; i++)
        {
            if (servidor.HasExited) break;
            if (await Task.Run(() => Servidor.Vivo())) return;
            await Task.Delay(300);
        }
        var log = Path.Combine(Programa.Dados, "vulto.log"); string fim = "";
        try { using (var f = new StreamReader(new FileStream(log, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))) fim = f.ReadToEnd().Trim().Split('\n').Last().Trim(); } catch { }
        throw new Exception(fim + "\n\nOs detalhes estão em " + log);
    }

    async Task AbrirTela()
    {
        tela = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Fundo };
        Controls.Add(tela); espera.BringToFront(); // escondida, ela nunca terminaria de carregar
        try { await tela.EnsureCoreWebView2Async(await CoreWebView2Environment.CreateAsync(null, Path.Combine(Programa.Dados, "janela"))); }
        catch (WebView2RuntimeNotFoundException) { throw new Exception("Falta o WebView2, que normalmente já vem no Windows. Instale pelo site da Microsoft: go.microsoft.com/fwlink/p/?LinkId=2124703"); }
        var c = tela.CoreWebView2;
        c.Settings.AreDevToolsEnabled = c.Settings.IsStatusBarEnabled = c.Settings.IsPasswordAutosaveEnabled = c.Settings.IsGeneralAutofillEnabled = false;
        // nada de fora abre aqui dentro: vai para o navegador da pessoa
        c.NewWindowRequested += (s, e) => { e.Handled = true; Fora(e.Uri); };
        c.NavigationStarting += (s, e) => { if (!e.Uri.StartsWith(Programa.Casa)) { e.Cancel = true; if (e.IsUserInitiated) Fora(e.Uri); } };
        c.NavigationCompleted += (s, e) => { espera.Visible = false; };
        c.ProcessFailed += (s, e) => { try { c.Reload(); } catch { } };
        c.Navigate(Programa.Casa);
    }

    static void Fora(string u)
    {
        Uri x; if (Uri.TryCreate(u, UriKind.Absolute, out x) && (x.Scheme == "https" || x.Scheme == "http")) Process.Start(new ProcessStartInfo(x.AbsoluteUri) { UseShellExecute = true });
    }

    async Task Olhar()
    {
        Dictionary<string, object> r = null;
        try { r = (Dictionary<string, object>)await Task.Run(() => Servidor.Pedir("fila", null)); } catch { }
        if (r == null) { await Caiu(); return; }
        if (saindo) return;
        ligada = Convert.ToBoolean(r["ligada"]); gerando = false; string agora = null;
        foreach (Dictionary<string, object> i in (object[])r["itens"])
        {
            int id = Convert.ToInt32(i["id"]); string s = (string)i["status"], velho; object t, p;
            string nome = i.TryGetValue("titulo", out t) && t is string && (string)t != "" ? (string)t : i.TryGetValue("tema", out t) ? t as string : null;
            if (nome == null) nome = "Um vídeo"; if (nome.Length > 110) nome = nome.Substring(0, 110) + "…";
            if (s == "gerando")
            {
                gerando = true;
                if (i.TryGetValue("passo", out p) && p is Dictionary<string, object>) { var d = (Dictionary<string, object>)p; agora = "Vulto for Dark Channels: gerando, passo " + d["n"] + " de " + d["de"]; }
            }
            antes.TryGetValue(id, out velho); antes[id] = s;
            if (!conhecida || velho == s) continue;
            if (s == "erro") Avisar("Um vídeo deu erro", nome, i["etapa"] as string == "envio" ? "#postagens/upload" : "#postagens/producao");
            else if (s == "para_aprovar" && (velho == "aprovado" || velho == "enviando")) { if (i["erro"] != null) Avisar("Um vídeo voltou para você conferir", nome, "#postagens/aprovar"); }
            else if (velho == "gerando" && s != "na_fila") Avisar("Vídeo pronto", nome, s == "para_aprovar" ? "#postagens/aprovar" : "#postagens/upload");
        }
        conhecida = true;
        pausar.Text = ligada ? "Pausar produção" : "Continuar produção"; pausar.Enabled = true;
        icone.Text = agora ?? (ligada ? "Vulto for Dark Channels: produção ligada" : "Vulto for Dark Channels: produção pausada");
    }

    async Task Caiu()
    {
        if (saindo) return;
        if (servidor != null && !servidor.HasExited) return; // só demorou a responder
        if (servidor != null && servidor.ExitCode == 0) { Fechar(); return; } // a pessoa clicou em Desligar
        if (await Task.Run(() => Servidor.Vivo())) return;
        quedas.RemoveAll(q => q < DateTime.Now.AddMinutes(-10)); quedas.Add(DateTime.Now);
        if (quedas.Count > 3) { Avisar("O Vulto parou", "Ele caiu várias vezes seguidas. Abra de novo e, se repetir, veja o arquivo vulto.log.", null); await Task.Delay(6000); Fechar(); return; }
        try { await Ligar(); if (tela != null && tela.CoreWebView2 != null) tela.CoreWebView2.Reload(); } catch { }
    }

    void PedirSair()
    {
        if (gerando && MessageBox.Show("Um vídeo está sendo feito. Se você sair agora, ele continua da última etapa pronta quando o Vulto abrir de novo.\n\nSair mesmo assim?", "Vulto for Dark Channels", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
        Fechar();
    }

    async void Fechar()
    {
        if (saindo) return;
        saindo = true; Hide(); icone.Visible = false;
        await Task.Run(() => Servidor.Desligar());
        try { if (servidor != null && !servidor.HasExited) servidor.Kill(); } catch { }
        if (tela != null) tela.Dispose();
        icone.Dispose(); Application.Exit();
    }
}

// CAEKit - aplica o padrao CAExperts de reports/monitores a qualquer simulacao
//
// Para cada contorno de ENTRADA ou SAIDA (pelo tipo: Velocity Inlet, Mass Flow Inlet,
// Stagnation Inlet, Pressure Outlet, Flow-Split Outlet...), cria:
//   CAE Vazao <contorno>        vazao massica                 (MassFlowReport)
//   CAE Pressao <contorno>      pressao media na area         (AreaAverageReport de Pressure)
//   CAE Temperatura <contorno>  temperatura media na vazao    (MassFlowAverageReport de Temperature)
//                               -> so se houver modelo de energia
// e, para cada report, o monitor ("<report> Monitor") e o grafico ("<report> Monitor Plot").
//
// O prefixo "CAE Vazao" faz o check-up montar o balanco de massa automaticamente.
// Reports que ja existem com o mesmo nome sao mantidos (rodar duas vezes nao duplica);
// se faltar o monitor ou o grafico de um report existente, eles sao criados.
//
// Uso: File > Macro > Play Macro... (ou starccm+ -batch PrepararCaso.java caso.sim)
// Depois rode algumas iteracoes para os monitores terem historico.
//
// Como no ExtrairResumo, so StarMacro e Simulation sao referenciados diretamente;
// o resto da API e chamado por reflexao e o que falhar vira aviso no Output.

import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import star.common.Simulation;
import star.common.StarMacro;

public class PrepararCaso extends StarMacro {

    private static final String PREFIXO_VAZAO = "CAE Vazao ";
    private static final String PREFIXO_PRESSAO = "CAE Pressao ";
    private static final String PREFIXO_TEMPERATURA = "CAE Temperatura ";

    private static final String[] PALAVRAS_ENTRADA = {"inlet", "entrada"};
    private static final String[] PALAVRAS_SAIDA = {"outlet", "saida", "flow-split", "flow split"};

    private final List<String> avisos = new ArrayList<>();
    private final List<String> criados = new ArrayList<>();
    private final List<String> existentes = new ArrayList<>();
    private final List<String> graficosCriados = new ArrayList<>();

    @Override
    public void execute() {
        Simulation sim = getActiveSimulation();
        boolean energia = temEnergia(sim);

        List<Object[]> alvos = new ArrayList<>(); // {regiao, contorno, rotulo}
        Set<String> nomesContorno = new HashSet<>();
        Set<String> repetidos = new HashSet<>();
        for (Object r : lista(chamarPrimeiro(chamar(sim, "getRegionManager"), "getRegions", "getObjects"))) {
            for (Object b : lista(chamarPrimeiro(chamar(r, "getBoundaryManager"), "getBoundaries", "getObjects"))) {
                Object tipo = chamarOpcional(b, "getBoundaryType");
                String papel = papel(tipo == null ? "" : nome(tipo));
                if (papel == null) {
                    continue;
                }
                String nb = nome(b);
                if (!nomesContorno.add(nb)) {
                    repetidos.add(nb);
                }
                alvos.add(new Object[] {r, b, nb});
            }
        }
        if (alvos.isEmpty()) {
            log(sim, "CAEKit: nenhum contorno de entrada/saida encontrado; nada a fazer.");
            return;
        }

        for (Object[] alvo : alvos) {
            String rotulo = (String) alvo[2];
            if (repetidos.contains(rotulo)) {
                rotulo = nome(alvo[0]) + " " + rotulo; // mesmo nome em regioes diferentes
            }
            Object contorno = alvo[1];
            criarRelatorio(sim, PREFIXO_VAZAO + rotulo, "star.flow.MassFlowReport", null, contorno);
            criarRelatorio(sim, PREFIXO_PRESSAO + rotulo, "star.base.report.AreaAverageReport", "Pressure", contorno);
            if (energia) {
                criarRelatorio(sim, PREFIXO_TEMPERATURA + rotulo, "star.flow.MassFlowAverageReport", "Temperature",
                        contorno);
            }
        }

        log(sim, "CAEKit: " + criados.size() + " report(s) criado(s) com monitor e grafico: " + criados);
        if (!existentes.isEmpty()) {
            log(sim, "CAEKit: ja existiam (mantidos): " + existentes);
        }
        if (!graficosCriados.isEmpty()) {
            log(sim, "CAEKit: " + graficosCriados.size() + " grafico(s) de monitor criado(s): " + graficosCriados);
        }
        if (!energia) {
            log(sim, "CAEKit: sem modelo de energia: reports de temperatura nao criados.");
        }
        for (String a : avisos) {
            log(sim, "CAEKit AVISO: " + a);
        }
        log(sim, "CAEKit: rode algumas iteracoes para os monitores terem historico.");
    }

    // ------------------------------------------------------------------ logica

    private static String papel(String tipoContorno) {
        String t = tipoContorno.toLowerCase(Locale.ROOT);
        for (String p : PALAVRAS_ENTRADA) {
            if (t.contains(p)) {
                return "entrada";
            }
        }
        for (String p : PALAVRAS_SAIDA) {
            if (t.contains(p)) {
                return "saida";
            }
        }
        return null;
    }

    private boolean temEnergia(Simulation sim) {
        for (Object c : lista(chamarPrimeiro(chamar(sim, "getContinuumManager"), "getObjects"))) {
            for (Object m : lista(chamarPrimeiro(chamarOpcional(c, "getModelManager"), "getObjects"))) {
                String classe = m.getClass().getSimpleName().toLowerCase(Locale.ROOT);
                String n = nome(m).toLowerCase(Locale.ROOT);
                if (classe.contains("energy") || classe.contains("temperature")
                        || n.contains("energy") || n.contains("temperature")) {
                    return true;
                }
            }
        }
        return false;
    }

    private void criarRelatorio(Simulation sim, String nome, String classe, String campo, Object contorno) {
        Object gerente = chamar(sim, "getReportManager");
        Object existente = acharPorNome(gerente, nome);
        if (existente != null) {
            existentes.add(nome);
            garantirMonitorEGrafico(sim, existente, nome); // repara casos preparados por versao antiga
            return;
        }
        Class<?> tipo = carregarClasse(classe);
        if (tipo == null) {
            avisos.add(nome + ": classe " + classe + " nao encontrada nesta versao");
            return;
        }
        Object report = chamar(gerente, "createReport", tipo);
        if (report == null) {
            return; // aviso ja registrado
        }
        chamar(report, "setPresentationName", nome);
        if (campo != null) {
            Object ff = chamar(chamar(sim, "getFieldFunctionManager"), "getFunction", campo);
            if (ff == null || !tentar(report, "setFieldFunction", ff)) {
                avisos.add(nome + ": nao foi possivel definir a field function '" + campo + "'");
            }
        }
        Object partes = chamar(report, "getParts");
        boolean ok = tentar(partes, "setObjects", Collections.singletonList(contorno))
                || tentarVarargs(partes, "setObjects", contorno);
        if (!ok) {
            avisos.add(nome + ": nao foi possivel selecionar o contorno '" + nome(contorno) + "'");
        }
        criados.add(nome);
        garantirMonitorEGrafico(sim, report, nome);
    }

    /**
     * Garante "<report> Monitor" e "<report> Monitor Plot". Validado no STAR 2502:
     * createMonitorAndPlot criou o monitor mas nenhum grafico, por isso o grafico e
     * conferido e, se faltar, criado com createMonitorPlot.
     */
    private void garantirMonitorEGrafico(Simulation sim, Object report, String nome) {
        Object monitores = chamar(sim, "getMonitorManager");
        String nomeMonitor = nome + " Monitor";
        Object monitor = acharPorNome(monitores, nomeMonitor);
        if (monitor == null) {
            Object vetor = vetorNeo(report);
            if (vetor != null) {
                tentar(monitores, "createMonitorAndPlot", vetor, true, "%1$s Plot");
            }
            monitor = acharPorNome(monitores, nomeMonitor);
        }
        if (monitor == null) {
            avisos.add(nome + ": monitor nao criado (crie pelo menu do report: Create Monitor and Plot)");
            return;
        }
        Object graficos = chamar(sim, "getPlotManager");
        String nomeGrafico = nomeMonitor + " Plot";
        if (acharPorNome(graficos, nomeGrafico) != null) {
            return;
        }
        Object vetor = vetorNeo(monitor);
        Object grafico = vetor == null ? null : chamarOpcional(graficos, "createMonitorPlot", vetor, nomeGrafico);
        if (grafico == null) {
            avisos.add(nome + ": monitor ok, mas o grafico do monitor nao foi criado");
            return;
        }
        if (!nomeGrafico.equals(nome(grafico))) {
            tentar(grafico, "setPresentationName", nomeGrafico);
        }
        graficosCriados.add(nomeGrafico);
    }

    private Object acharPorNome(Object gerente, String nome) {
        for (Object o : lista(chamarPrimeiro(gerente, "getObjects"))) {
            if (nome.equals(nome(o))) {
                return o;
            }
        }
        return null;
    }

    private Object vetorNeo(Object... itens) {
        Class<?> c = carregarClasse("star.base.neo.NeoObjectVector");
        if (c == null) {
            avisos.add("star.base.neo.NeoObjectVector nao encontrada");
            return null;
        }
        try {
            Constructor<?> k = c.getConstructor(Object[].class);
            return k.newInstance((Object) itens);
        } catch (Throwable e) {
            avisos.add("NeoObjectVector: " + descrever(e));
            return null;
        }
    }

    private Class<?> carregarClasse(String nome) {
        ClassLoader[] carregadores = {
            getClass().getClassLoader(),
            StarMacro.class.getClassLoader(),
            Thread.currentThread().getContextClassLoader(),
        };
        for (ClassLoader cl : carregadores) {
            if (cl == null) {
                continue;
            }
            try {
                return Class.forName(nome, true, cl);
            } catch (Throwable e) {
                // tenta o proximo
            }
        }
        return null;
    }

    // --------------------------------------------------------------- reflexao
    // (mesmos auxiliares do ExtrairResumo: uma macro do STAR e um arquivo unico)

    private Object chamar(Object alvo, String metodo, Object... args) {
        return chamarPrimeiro(alvo, new String[] {metodo}, args, true);
    }

    private Object chamarOpcional(Object alvo, String metodo, Object... args) {
        return chamarPrimeiro(alvo, new String[] {metodo}, args, false);
    }

    private Object chamarPrimeiro(Object alvo, String... metodos) {
        return chamarPrimeiro(alvo, metodos, new Object[0], true);
    }

    private Object chamarPrimeiro(Object alvo, String[] metodos, Object[] args, boolean avisar) {
        if (alvo == null) {
            return null;
        }
        for (String metodo : metodos) {
            Method m = acharMetodo(alvo.getClass(), metodo, args);
            if (m == null) {
                continue;
            }
            try {
                return invocar(m, alvo, args);
            } catch (Throwable e) {
                avisos.add(alvo.getClass().getSimpleName() + "." + metodo + "(): " + descrever(e));
                return null;
            }
        }
        if (avisar) {
            avisos.add(alvo.getClass().getSimpleName() + "." + String.join("/", metodos)
                    + "(): metodo nao encontrado nesta versao");
        }
        return null;
    }

    private boolean tentar(Object alvo, String metodo, Object... args) {
        if (alvo == null) {
            return false;
        }
        Method m = acharMetodo(alvo.getClass(), metodo, args);
        if (m == null) {
            return false;
        }
        try {
            invocar(m, alvo, args);
            return true;
        } catch (Throwable e) {
            return false;
        }
    }

    /** Chama um metodo varargs de um unico argumento: metodo(Tipo... itens) com itens = {arg}. */
    private boolean tentarVarargs(Object alvo, String metodo, Object arg) {
        if (alvo == null) {
            return false;
        }
        for (Method m : alvo.getClass().getMethods()) {
            if (!m.getName().equals(metodo) || !m.isVarArgs() || m.getParameterCount() != 1) {
                continue;
            }
            Class<?> componente = m.getParameterTypes()[0].getComponentType();
            if (!componente.isInstance(arg)) {
                continue;
            }
            Object vetor = Array.newInstance(componente, 1);
            Array.set(vetor, 0, arg);
            try {
                invocar(m, alvo, new Object[] {vetor});
                return true;
            } catch (Throwable e) {
                return false;
            }
        }
        return false;
    }

    private static Object invocar(Method m, Object alvo, Object[] args) throws Throwable {
        try {
            try {
                return m.invoke(alvo, args);
            } catch (IllegalAccessException e) {
                m.setAccessible(true);
                return m.invoke(alvo, args);
            }
        } catch (InvocationTargetException e) {
            throw e.getCause() != null ? e.getCause() : e;
        }
    }

    private static Method acharMetodo(Class<?> classe, String nome, Object[] args) {
        for (Method m : classe.getMethods()) {
            if (!m.getName().equals(nome) || m.getParameterCount() != args.length) {
                continue;
            }
            Class<?>[] tipos = m.getParameterTypes();
            boolean compativel = true;
            for (int i = 0; i < tipos.length && compativel; i++) {
                compativel = aceita(tipos[i], args[i]);
            }
            if (compativel) {
                return m;
            }
        }
        return null;
    }

    private static final Map<Class<?>, Class<?>> EMBRULHOS = new HashMap<>();
    static {
        EMBRULHOS.put(int.class, Integer.class);
        EMBRULHOS.put(long.class, Long.class);
        EMBRULHOS.put(double.class, Double.class);
        EMBRULHOS.put(float.class, Float.class);
        EMBRULHOS.put(boolean.class, Boolean.class);
        EMBRULHOS.put(short.class, Short.class);
        EMBRULHOS.put(byte.class, Byte.class);
        EMBRULHOS.put(char.class, Character.class);
    }

    private static boolean aceita(Class<?> tipo, Object arg) {
        if (arg == null) {
            return !tipo.isPrimitive();
        }
        if (tipo.isPrimitive()) {
            return EMBRULHOS.get(tipo) == arg.getClass();
        }
        return tipo.isInstance(arg);
    }

    private String nome(Object o) {
        if (o == null) {
            return null;
        }
        Method m = acharMetodo(o.getClass(), "getPresentationName", new Object[0]);
        if (m != null) {
            try {
                Object r = invocar(m, o, new Object[0]);
                if (r != null) {
                    return r.toString();
                }
            } catch (Throwable e) {
                // cai no toString
            }
        }
        return o.toString();
    }

    private static List<Object> lista(Object o) {
        if (o instanceof Collection) {
            return new ArrayList<Object>((Collection<?>) o);
        }
        if (o instanceof Object[]) {
            return new ArrayList<Object>(Arrays.asList((Object[]) o));
        }
        return new ArrayList<Object>();
    }

    private static String descrever(Throwable e) {
        String msg = e.getMessage();
        return e.getClass().getSimpleName() + (msg == null ? "" : ": " + msg);
    }

    private void log(Simulation sim, String mensagem) {
        if (!tentar(sim, "println", mensagem)) {
            System.out.println(mensagem);
        }
    }
}

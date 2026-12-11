import java.io.FileWriter;
import java.io.IOException;
import java.util.Arrays;
import java.util.Collection;

import star.common.Simulation;

/**
 * Simula uma sessao do STAR-CCM+ com objetos falsos que tem os mesmos nomes de
 * metodo que a macro procura. Testa a LOGICA da macro (reflexao, JSON, CSV),
 * nao a API real do STAR - essa so se valida rodando na instalacao.
 */
public class HarnessExtrator {

    public static class Nomeado {
        private final String nome;
        public Nomeado(String nome) { this.nome = nome; }
        public String getPresentationName() { return nome; }
    }

    public static class Gerente {
        private final Collection<Object> objetos;
        public Gerente(Object... objetos) { this.objetos = Arrays.asList(objetos); }
        public Collection<Object> getObjects() { return objetos; }
    }

    public static class Contorno extends Nomeado {
        private final Nomeado tipo;
        public Contorno(String nome, String tipo) { super(nome); this.tipo = new Nomeado(tipo); }
        public Nomeado getBoundaryType() { return tipo; }
    }

    public static class Regiao extends Nomeado {
        public Regiao(String nome) { super(nome); }
        public Nomeado getPhysicsContinuum() { return new Nomeado("Physics 1"); }
        public Gerente getBoundaryManager() {
            return new Gerente(new Contorno("entrada", "Velocity Inlet"),
                    new Contorno("saida", "Pressure Outlet"), new Contorno("Default", "Wall"));
        }
    }

    public static class Continuo extends Nomeado {
        public Continuo() { super("Physics 1"); }
        public Gerente getModelManager() {
            return new Gerente(new Nomeado("Segregated Flow"), new Nomeado("K-Epsilon Turbulence"));
        }
    }

    public static class Relatorio extends Nomeado {
        private final double valor;
        private final String unidade;
        public Relatorio(String nome, double valor, String unidade) {
            super(nome); this.valor = valor; this.unidade = unidade;
        }
        public double getReportMonitorValue() { return valor; }
        public Nomeado getUnits() { return new Nomeado(unidade); }
    }

    public static class RelatorioQueFalha extends Nomeado {
        public RelatorioQueFalha() { super("Report Quebrado"); }
        public double getReportMonitorValue() { throw new IllegalStateException("sem solucao"); }
    }

    public static class ResidualPlot extends Nomeado {
        public ResidualPlot() { super("Residuals"); }
        public void export(String caminho, String sep) throws IOException {
            try (FileWriter w = new FileWriter(caminho)) {
                w.write("\"Iteration\",\"Continuity\",\"X-momentum\"\n1,1.0,1.0\n2,0.1,0.2\n3,0.001,0.002\n");
            }
        }
    }

    public static class PlotSemExport extends Nomeado {
        public PlotSemExport() { super("Plot / Estranho"); }
    }

    public static class CenaFalsa extends Nomeado {
        public CenaFalsa() { super("Vector Scene 1"); }
        public void printAndWait(String caminho, int mag, int largura, int altura, boolean aa, boolean transp)
                throws IOException {
            try (FileWriter w = new FileWriter(caminho)) { w.write("png " + largura + "x" + altura); }
        }
    }

    public static class Malha extends Nomeado {
        public Malha() { super("Volume Mesh"); }
        public long getCellCount() { return 123456L; }
    }

    public static class Representacoes {
        public Object getObject(String nome) { return "Volume Mesh".equals(nome) ? new Malha() : null; }
    }

    public static class Iterador { public int getCurrentIteration() { return 1500; } }
    public static class Solucao { public double getPhysicalTime() { return 0.0; } }
    public static class SegregatedFlowSolver extends Nomeado { public SegregatedFlowSolver() { super("Segregated Flow"); } }

    public static class SimFalsa extends Simulation {
        public String getPresentationName() { return "tubo \"teste\""; }
        public String getSessionPath() { return "C:\\casos\\tubo.sim"; }
        public Iterador getSimulationIterator() { return new Iterador(); }
        public Solucao getSolution() { return new Solucao(); }
        public Gerente getSolverManager() { return new Gerente(new SegregatedFlowSolver()); }
        public Gerente getRegionManager() { return new Gerente(new Regiao("Fluido")); }
        public Gerente getContinuumManager() { return new Gerente(new Continuo()); }
        public Representacoes getRepresentationManager() { return new Representacoes(); }
        public Gerente getReportManager() {
            return new Gerente(new Relatorio("Vazao Entrada", 1.25, "kg/s"),
                    new Relatorio("Vazao Saida", -1.249, "kg/s"), new RelatorioQueFalha());
        }
        public Gerente getPlotManager() { return new Gerente(new ResidualPlot(), new PlotSemExport()); }
        public Gerente getSceneManager() { return new Gerente(new CenaFalsa()); }
        public void println(String s) { System.out.println("[sim] " + s); }
        // sem getStarVersion etc.: a macro precisa tolerar a ausencia
    }

    public static void main(String[] args) {
        Simulation.ativaParaTeste = new SimFalsa();
        System.setProperty("caekit.saida", args[0]);
        new ExtrairResumo().execute();
    }
}

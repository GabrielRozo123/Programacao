import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import star.base.neo.NeoObjectVector;
import star.base.report.Report;
import star.common.Simulation;

/** Simulacao falsa para testar a LOGICA do PrepararCaso (nao a API real do STAR). */
public class HarnessPreparar {

    public static class Nomeado {
        private final String nome;
        public Nomeado(String nome) { this.nome = nome; }
        public String getPresentationName() { return nome; }
    }

    public static class Gerente {
        public final List<Object> objetos = new ArrayList<>();
        public Gerente(Object... itens) { for (Object o : itens) objetos.add(o); }
        public Collection<Object> getObjects() { return objetos; }
    }

    public static class Contorno extends Nomeado {
        private final Nomeado tipo;
        public Contorno(String nome, String tipo) { super(nome); this.tipo = new Nomeado(tipo); }
        public Nomeado getBoundaryType() { return tipo; }
    }

    public static class Regiao extends Nomeado {
        private final Gerente contornos;
        public Regiao(String nome, Contorno... cs) { super(nome); contornos = new Gerente((Object[]) cs); }
        public Gerente getBoundaryManager() { return contornos; }
    }

    public static class CoupledEnergyModel extends Nomeado { public CoupledEnergyModel() { super("Coupled Energy"); } }

    public static class Continuo extends Nomeado {
        private final Gerente modelos;
        public Continuo(boolean energia) {
            super("Fluid");
            modelos = energia ? new Gerente(new Nomeado("Coupled Flow"), new CoupledEnergyModel())
                              : new Gerente(new Nomeado("Coupled Flow"));
        }
        public Gerente getModelManager() { return modelos; }
    }

    public static class GerenteReports extends Gerente {
        public Report createReport(Class<?> tipo) throws Exception {
            Report r = (Report) tipo.getDeclaredConstructor().newInstance();
            objetos.add(r);
            return r;
        }
    }

    public static class GerenteCampos {
        public Object getFunction(String nome) { return new Nomeado(nome); }
    }

    /** Como observado no STAR 2502: createMonitorAndPlot cria o monitor, mas nenhum grafico. */
    public static class GerenteMonitores extends Gerente {
        public final List<String> criados = new ArrayList<>();
        public void createMonitorAndPlot(NeoObjectVector v, boolean comPlot, String formato) {
            for (Object o : v.itens) {
                String nome = ((Report) o).getPresentationName();
                criados.add(nome);
                objetos.add(new Nomeado(nome + " Monitor"));
            }
        }
    }

    public static class Grafico {
        private String nome = "Monitor Plot 1";
        public final Object[] monitores;
        Grafico(Object[] monitores) { this.monitores = monitores; }
        public String getPresentationName() { return nome; }
        public void setPresentationName(String n) { nome = n; }
    }

    public static class GerenteGraficos extends Gerente {
        public Grafico createMonitorPlot(NeoObjectVector v, String nome) {
            Grafico g = new Grafico(v.itens);  // ignora o nome, para testar o setPresentationName
            objetos.add(g);
            return g;
        }
    }

    public static class SimFalsa extends Simulation {
        final GerenteReports reports = new GerenteReports();
        final GerenteMonitores monitores = new GerenteMonitores();
        final GerenteGraficos graficos = new GerenteGraficos();
        final boolean energia;
        SimFalsa(boolean energia) { this.energia = energia; }
        public Gerente getRegionManager() {
            return new Gerente(
                new Regiao("Fluido", new Contorno("Inlet", "Velocity Inlet"), new Contorno("Outlet", "Pressure Outlet"),
                           new Contorno("Parede", "Wall"), new Contorno("Default", "Wall")),
                new Regiao("Solido", new Contorno("Outlet", "Pressure Outlet")));  // nome repetido
        }
        public Gerente getContinuumManager() { return new Gerente(new Continuo(energia)); }
        public GerenteReports getReportManager() { return reports; }
        public GerenteCampos getFieldFunctionManager() { return new GerenteCampos(); }
        public GerenteMonitores getMonitorManager() { return monitores; }
        public GerenteGraficos getPlotManager() { return graficos; }
        public void println(String s) { System.out.println("[sim] " + s); }
    }

    public static void main(String[] args) {
        SimFalsa sim = new SimFalsa(Boolean.parseBoolean(args[0]));
        Simulation.ativaParaTeste = sim;
        new PrepararCaso().execute();
        new PrepararCaso().execute(); // segunda vez nao pode duplicar
        for (Object o : sim.reports.objetos) {
            Report r = (Report) o;
            Object alvo = r.partes.objetos.isEmpty() ? null : ((Nomeado) r.partes.objetos.get(0)).getPresentationName();
            Object campo = r.campo == null ? null : ((Nomeado) r.campo).getPresentationName();
            System.out.println("REPORT|" + r.getClass().getSimpleName() + "|" + r.getPresentationName() + "|" + alvo + "|" + campo);
        }
        for (String m : sim.monitores.criados) System.out.println("MONITOR|" + m);
        for (Object o : sim.graficos.objetos) {
            Grafico g = (Grafico) o;
            System.out.println("PLOT|" + g.getPresentationName() + "|" + ((Nomeado) g.monitores[0]).getPresentationName());
        }
    }
}

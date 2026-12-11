package star.common;

/** Stub minimo, so para compilar e testar a macro fora do STAR-CCM+. */
public abstract class StarMacro {
    public abstract void execute();

    public Simulation getActiveSimulation() {
        return Simulation.ativaParaTeste;
    }

    public String resolvePath(String caminho) {
        return caminho;
    }
}

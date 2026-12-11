package star.base.report;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/** Report falso para teste: guarda nome, field function e partes selecionadas. */
public class Report {
    public static class Partes {
        public final List<Object> objetos = new ArrayList<>();
        public void setObjects(Collection<?> itens) { objetos.clear(); objetos.addAll(itens); }
    }

    private String nome = getClass().getSimpleName();
    public Object campo;
    public final Partes partes = new Partes();

    public String getPresentationName() { return nome; }
    public void setPresentationName(String nome) { this.nome = nome; }
    public Partes getParts() { return partes; }
}

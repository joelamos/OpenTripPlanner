import java.io.BufferedWriter;
import java.io.File;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import java.util.zip.CRC32;
import java.util.zip.GZIPOutputStream;
import org.opentripplanner.graph_builder.issue.api.DataImportIssueStore;
import org.opentripplanner.graph_builder.module.osm.storage.OsmDatabase;
import org.opentripplanner.osm.DefaultOsmProvider;
import org.opentripplanner.osm.model.OsmEntity;
import org.opentripplanner.osm.model.OsmWay;
import org.opentripplanner.osm.tagmapping.OsmTagMapperSource;
import org.opentripplanner.osm.wayproperty.WayProperties;
import org.opentripplanner.osm.wayproperty.WayPropertySet;

/**
 * Write every way and area that OpenTripPlanner keeps after it has read an extract and processed the
 * relations, which is what it builds the street graph from. Unlike the graph, this doesn't differ
 * between two equal runs. Tab-separated columns: type and ID, checksum of the nodes and all other
 * tags, tags of the cycling networks, then for each tag mapper the bicycle safety in both directions
 * and a checksum of the walk safety and permissions. Tags like "rcn;rwn=yes", which base makes from a
 * list in network, are in the column of the networks.
 *
 *   java -cp otp-shaded.jar DumpWays.java extract.osm.pbf ways.tsv.gz
 */
class DumpWays {

  private static final List<String> NETWORKS = List.of("lcn", "rcn", "ncn", "icn");
  private static final Map<OsmTagMapperSource, WayPropertySet> MAPPERS = new LinkedHashMap<>();

  public static void main(String[] args) throws Exception {
    for (var m : List.of("DEFAULT", "GERMANY", "NORWAY", "FINLAND", "UK")) {
      var source = OsmTagMapperSource.valueOf(m);
      MAPPERS.put(source, source.getInstance().buildWayPropertySet());
    }
    var osmdb = new OsmDatabase(DataImportIssueStore.NOOP);
    new DefaultOsmProvider(new File(args[0]), false).readOsm(osmdb);
    osmdb.postLoad();

    var ways = new ArrayList<OsmWay>(osmdb.getWays());
    ways.sort(Comparator.comparingLong(OsmWay::getId));
    var areas = new TreeMap<String, OsmEntity>();
    for (var group : List.of(osmdb.getWalkableAreas(), osmdb.getParkAndRideAreas(), osmdb.getBikeParkingAreas())) {
      group.forEach(a -> areas.put(a.parent.getClass().getSimpleName() + a.parent.getId(), a.parent));
    }
    try (
      var out = new BufferedWriter(
        new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Path.of(args[1])), 1 << 16)),
        1 << 20
      )
    ) {
      int chunk = 200_000;
      for (int start = 0; start < ways.size(); start += chunk) {
        out.write(
          IntStream.range(start, Math.min(start + chunk, ways.size()))
            .parallel()
            .mapToObj(i -> line(ways.get(i)))
            .collect(Collectors.joining())
        );
      }
      for (var area : areas.values()) {
        out.write(line(area));
      }
    }
    System.out.println("ways " + ways.size() + " areas " + areas.size());
  }

  private static String line(OsmEntity e) {
    var tags = e.getTags() == null ? new TreeMap<String, String>() : new TreeMap<>(e.getTags());
    var keys = tags.keySet().stream().filter(k -> NETWORKS.contains(k) || k.contains(";")).toList();
    var networks = keys.stream().map(k -> k + "=" + tags.get(k)).collect(Collectors.joining(","));
    keys.forEach(tags::remove);
    var way = e instanceof OsmWay w ? w : null;
    var row = new StringBuilder(e.getClass().getSimpleName() + "/" + e.getId());
    row.append('\t').append(checksum(tags + (way == null ? "" : way.getNodeRefs().toString())));
    row.append('\t').append(networks);
    for (var set : MAPPERS.values()) {
      WayProperties there, back;
      if (way != null) {
        var both = set.getDataForWay(way);
        there = both.forward();
        back = both.backward();
      } else {
        there = back = set.getDataForEntity(e);
      }
      row.append('\t').append(there.bicycleSafety()).append('/').append(back.bicycleSafety());
      row
        .append('\t')
        .append(checksum(there.walkSafety() + " " + back.walkSafety() + there.getPermission() + back.getPermission()));
    }
    return row.append('\n').toString();
  }

  private static String checksum(String s) {
    var crc = new CRC32();
    crc.update(s.getBytes(StandardCharsets.UTF_8));
    return Long.toHexString(crc.getValue() << 32 | (s.hashCode() & 0xffffffffL));
  }
}

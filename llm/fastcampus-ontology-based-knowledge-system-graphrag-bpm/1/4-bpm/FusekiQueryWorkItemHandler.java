package com.example.handlers;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.kie.api.runtime.process.WorkItem;
import org.kie.api.runtime.process.WorkItemHandler;
import org.kie.api.runtime.process.WorkItemManager;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

public class FusekiQueryWorkItemHandler implements WorkItemHandler {

  private static final String ENDPOINT = "http://localhost:3030/fc/query";
  private static final int TIMEOUT_MS = 8000;

  private final ObjectMapper mapper = new ObjectMapper();

  @Override
  public void executeWorkItem(WorkItem wi, WorkItemManager wim) {
    final String placeInput  = asString(wi.getParameter("place"));
    final String customQuery = asString(wi.getParameter("sparql"));

    String sparql = (customQuery != null && !customQuery.isEmpty())
        ? customQuery
        : buildLectureFinalQuery();

    // :place_POI014 치환
    final String place = normalizePlace(placeInput);
    sparql = sparql.replace(":place_POI014", place);

    Map<String, Object> out = new HashMap<>();
    
    System.err.println("[QUERY] " + sparql);
    try {
      String body = postSparql(ENDPOINT, sparql);

      JsonNode root = mapper.readTree(body);
      JsonNode bindings = root.path("results").path("bindings");

      if (!bindings.isArray() || bindings.size() == 0) {
        // 결과 없음: 0/NULL로 채워 완료
        out.put("secCount", 0);
        out.put("guideCount", 0);
        out.put("cashierCount", 0);
        out.put("staffFinal", 0);
        out.put("ctxCongestion", null);
        out.put("forecastTime", null);
        wim.completeWorkItem(wi.getId(), out);
        return;
      }

      JsonNode b = bindings.get(bindings.size() - 1); // ORDER BY ?t 기준 마지막 행

      String level = sval(b, "level");
      String t     = sval(b, "t");
      int sec      = ival(b, "secStaff");
      int gud      = ival(b, "guideStaff");
      int csh      = ival(b, "cashierStaff");
      int total    = ival(b, "staffFinal");

      out.put("secCount", sec);
      out.put("guideCount", gud);
      out.put("cashierCount", csh);
      out.put("staffFinal", total);
      out.put("ctxCongestion", level);
      out.put("forecastTime", t);

      wim.completeWorkItem(wi.getId(), out);

    } catch (Exception e) {
      // 실패 시에도 흐름은 진행
      out.put("secCount", 0);
      out.put("guideCount", 0);
      out.put("cashierCount", 0);
      out.put("staffFinal", 0);
      out.put("ctxCongestion", null);
      out.put("forecastTime", null);
      wim.completeWorkItem(wi.getId(), out);
      System.err.println("[FusekiQueryWIH] SPARQL call failed: " + e.getMessage());
    }
  }

  @Override
  public void abortWorkItem(WorkItem workItem, WorkItemManager manager) { }

  // ---- helpers ----
  private static String asString(Object o) { return o == null ? null : String.valueOf(o); }

  private static String sval(JsonNode binding, String var) {
    JsonNode v = binding.path(var).path("value");
    return v.isMissingNode() ? null : v.asText(null);
  }

  private static int ival(JsonNode binding, String var) {
    String s = sval(binding, var);
    if (s == null || s.isEmpty()) return 0;
    try {
      return (int) Math.round(Double.parseDouble(s));
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  private static String normalizePlace(String raw) {
    if (raw == null || raw.trim().isEmpty()) return ":place_POI014";
    String p = raw.trim();
    if (p.startsWith(":") || p.startsWith("<")) return p;
    if (p.contains("://")) return "<" + p + ">";
    return ":" + p;
  }

  private static String postSparql(String endpoint, String sparql) throws Exception {
    URL url = new URL(endpoint);
    HttpURLConnection conn = (HttpURLConnection) url.openConnection();
    conn.setRequestMethod("POST");
    conn.setConnectTimeout(TIMEOUT_MS);
    conn.setReadTimeout(TIMEOUT_MS);
    conn.setDoOutput(true);
    conn.setRequestProperty("Content-Type", "application/sparql-query; charset=UTF-8");
    conn.setRequestProperty("Accept", "application/sparql-results+json");

    try (OutputStream os = conn.getOutputStream()) {
      os.write(sparql.getBytes(StandardCharsets.UTF_8));
    }

    int code = conn.getResponseCode();
    InputStream is = code / 100 == 2 ? conn.getInputStream() : conn.getErrorStream();
    StringBuilder sb = new StringBuilder();
    try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
      String line;
      while ((line = br.readLine()) != null) sb.append(line).append('\n');
    }
    if (code / 100 != 2) {
      throw new RuntimeException("HTTP " + code + " : " + sb);
    }
    return sb.toString();
  }

  // Java 8/11 호환: 긴 문자열은 + 연결
  private static String buildLectureFinalQuery() {
    return
      "PREFIX : <http://k.fc/onto#>\n" +
      "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n" +
      "SELECT ?t ?level ?min ?max ?ratioPerCapita ?minStaff ?hour ?securityMul ?female ?age20 ?age30\n" +
      "       ?staffBase ?staffAfterMul ?staffFinal ?secStaff ?guideStaff ?cashierStaff\n" +
      "WHERE {\n" +
      "  GRAPH <http://k.fc/onto> {\n" +
      "    ?f a :Forecast ;\n" +
      "       :forPlace :place_POI014 ;\n" +
      "       :forecastTime ?t ;\n" +
      "       :forecastCongestionLevel ?level ;\n" +
      "       :forecastPopulationMin ?min ;\n" +
      "       :forecastPopulationMax ?max .\n" +
      "  }\n" +
      "  GRAPH <http://k.fc/onto> {\n" +
      "    ?policy a :StaffPolicy ;\n" +
      "            :appliesLevel ?level ;\n" +
      "            :ratioPerCapita ?ratioPerCapita ;\n" +
      "            :minStaff ?minStaff ;\n" +
      "            :roleWeightSecurity ?wSec ;\n" +
      "            :roleWeightGuide ?wGuide ;\n" +
      "            :roleWeightCashier ?wCash .\n" +
      "  }\n" +
      "  GRAPH <http://k.fc/onto> {\n" +
      "    :place_POI014 :femaleRate ?female ;\n" +
      "                   :ageRate_20 ?age20 ;\n" +
      "                   :ageRate_30 ?age30 .\n" +
      "  }\n" +
      "  BIND(HOURS(?t) AS ?hour)\n" +
      "  OPTIONAL {\n" +
      "    GRAPH <http://k.fc/onto> {\n" +
      "      ?tb a :TimeBand ;\n" +
      "          :bandStartHour ?hS ;\n" +
      "          :bandEndHour ?hE ;\n" +
      "          :securityMultiplier ?securityMul0 .\n" +
      "    }\n" +
      "    FILTER(?hS <= ?hour && ?hour < ?hE)\n" +
      "  }\n" +
      "  BIND(COALESCE(xsd:decimal(?securityMul0), 1.0) AS ?securityMul)\n" +
      "  BIND( CEIL( xsd:decimal(?max) / xsd:decimal(?ratioPerCapita) ) AS ?staffByRatio )\n" +
      "  BIND( IF(?staffByRatio < ?minStaff, ?minStaff, ?staffByRatio) AS ?staffBase )\n" +
      "  BIND( xsd:decimal(?wSec) * xsd:decimal(?securityMul) AS ?wSec2 )\n" +
      "  BIND( (?wSec2 + xsd:decimal(?wGuide) + xsd:decimal(?wCash)) AS ?wSum )\n" +
      "  BIND( ?staffBase AS ?staffAfterMul )\n" +
      "  OPTIONAL {\n" +
      "    GRAPH <http://k.fc/onto> {\n" +
      "      ?rule a :DemographicRule ;\n" +
      "             :metric :femaleRate ;\n" +
      "             :threshold ?th ;\n" +
      "             :extraStaff ?extra ;\n" +
      "             :extraStaffRole :RoleGuide .\n" +
      "    }\n" +
      "  }\n" +
      "  BIND( IF(BOUND(?rule) && xsd:decimal(?female) > xsd:decimal(?th), xsd:decimal(?extra), 0) AS ?demoExtra )\n" +
      "  BIND( CEIL( xsd:decimal(?staffAfterMul) * (?wSec2 / ?wSum) ) AS ?secStaff0 )\n" +
      "  BIND( CEIL( xsd:decimal(?staffAfterMul) * (xsd:decimal(?wGuide) / ?wSum) ) AS ?guideStaff0 )\n" +
      "  BIND( xsd:decimal(?staffAfterMul) - ?secStaff0 - ?guideStaff0 AS ?cashierStaff0 )\n" +
      "  BIND( ?secStaff0 AS ?secStaff )\n" +
      "  BIND( ?guideStaff0 + ?demoExtra AS ?guideStaff )\n" +
      "  BIND( ?cashierStaff0 AS ?cashierStaff )\n" +
      "  BIND( (?secStaff + ?guideStaff + ?cashierStaff) AS ?staffFinal )\n" +
      "}\n" +
      "ORDER BY ?t\n";
  }
}

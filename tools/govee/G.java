package nl.dijkman.plafondled;
public class G { public static void main(String[] a) throws Exception {
  String f = Govee.find(1500); System.out.println("find " + f);
  String ip = new org.json.JSONArray(f).getJSONObject(0).getString("ip");
  System.out.println("turn " + Govee.request(ip, "{\"msg\":{\"cmd\":\"turn\",\"data\":{\"value\":1}}}"));
  System.out.println("bri " + Govee.request(ip, "{\"msg\":{\"cmd\":\"brightness\",\"data\":{\"value\":33}}}"));
  System.out.println("col " + Govee.request(ip, "{\"msg\":{\"cmd\":\"colorwc\",\"data\":{\"color\":{\"r\":1,\"g\":2,\"b\":3},\"colorTemInKelvin\":0}}}"));
  Thread.sleep(200);
  System.out.println("st " + Govee.request(ip, "{\"msg\":{\"cmd\":\"devStatus\",\"data\":{}}}"));
  try { Govee.request(ip, "{\"msg\":{\"cmd\":\"scan\",\"data\":{}}}"); } catch (Exception e) { System.out.println("blocked: " + e.getMessage()); }
}}

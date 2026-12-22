package dev.geoverse.bench;
import io.tileverse.parquetry.data.ReadOptions;
import io.tileverse.parquetry.dataset.ParquetSource;
import io.tileverse.parquetry.filter.*;
import io.tileverse.parquetry.io.ByteRangeSource;
import io.tileverse.parquetry.record.ParquetRecord;
import io.tileverse.parquetry.schema.ColumnPath;
import io.tileverse.storage.RangeReader;
import java.net.*;
import java.net.http.*;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;
import java.io.*;
public class LayoutBench {
 static final ColumnPath ID=ColumnPath.of("osm_id"), TYPE=ColumnPath.of("osm_type"), G=ColumnPath.of("geometry"), X=ColumnPath.of("bbox","xmin"), Y=ColumnPath.of("bbox","ymin"), XX=ColumnPath.of("bbox","xmax"), YY=ColumnPath.of("bbox","ymax");
 static class Reader implements RangeReader {
  final String source; final FileChannel file; final HttpClient http; final long size;
  Reader(String s) throws Exception {source=s; if(s.startsWith("http")){file=null;http=HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build(); var r=http.send(HttpRequest.newBuilder(URI.create(s)).method("HEAD",HttpRequest.BodyPublishers.noBody()).build(),HttpResponse.BodyHandlers.discarding()); if(r.statusCode()!=200)throw new IOException("HEAD "+r.statusCode());size=Long.parseLong(r.headers().firstValue("Content-Length").orElseThrow());}else{http=null;file=FileChannel.open(Path.of(s));size=file.size();}}
  public ByteBuffer readRange(long offset,int length){try{if(offset<0||length<0||offset>size)throw new IOException("invalid range");int n=(int)Math.min(length,size-offset);if(n==0)return ByteBuffer.allocate(0);if(file!=null){ByteBuffer b=ByteBuffer.allocate(n);while(b.hasRemaining()){int k=file.read(b,offset+b.position());if(k<0)throw new EOFException();}return b.flip();}var r=http.send(HttpRequest.newBuilder(URI.create(source)).header("Range","bytes="+offset+"-"+(offset+n-1)).build(),HttpResponse.BodyHandlers.ofByteArray());if(r.statusCode()!=206||r.body().length!=n)throw new IOException("invalid range response "+r.statusCode());return ByteBuffer.wrap(r.body());}catch(Exception e){throw new RuntimeException(e);}}
  public int readRange(long offset,int length,ByteBuffer target){var b=readRange(offset,Math.min(length,target.remaining()));int n=b.remaining();target.put(b);return n;}
  public OptionalLong size(){return OptionalLong.of(size);} public String getSourceIdentifier(){return source;} public void close() throws IOException{if(file!=null)file.close();}
 }
 public static void main(String[] a)throws Exception{
  float x=Float.parseFloat(a[2]),y=Float.parseFloat(a[3]),xx=Float.parseFloat(a[4]),yy=Float.parseFloat(a[5]);
  var pred=new Predicate.And(List.of(new Predicate.LtEq(X,new Value.FloatVal(xx)),new Predicate.GtEq(XX,new Value.FloatVal(x)),new Predicate.LtEq(Y,new Value.FloatVal(yy)),new Predicate.GtEq(YY,new Value.FloatVal(y))));
  boolean full=a[1].equals("geometry");var projection=Projection.ofPhysical(full?List.of(ID,TYPE,G,X,Y,XX,YY):List.of(ID,TYPE));
  long start=System.nanoTime();try(var reader=new Reader(a[0]);var bytes=ByteRangeSource.of(reader)){
   var ds=ParquetSource.open(bytes);System.out.printf(Locale.ROOT,"V9,open,%.6f,0,0,0%n",(System.nanoTime()-start)/1e6);System.out.flush();
   for(String phase:List.of("cold","warm")){long t=System.nanoTime(),count=0,sum=0,xor=0;try(var stream=ds.read(pred,projection,ReadOptions.DEFAULTS)){var it=stream.iterator();while(it.hasNext()){ParquetRecord r=it.next();long h=r.getLong(ID)*0x9e3779b97f4a7c15L;h^=Objects.hashCode(r.getString(TYPE));if(full){h=31*h+Arrays.hashCode(r.getBinary(G));for(var p:List.of(X,Y,XX,YY))h=31*h+(r.isNull(p)?0:Float.floatToIntBits(r.getFloat(p)));}count++;sum+=h;xor^=h;}}
    System.out.printf(Locale.ROOT,"V9,%s,%.6f,%d,%d,%d%n",phase,(System.nanoTime()-t)/1e6,count,sum,xor);System.out.flush();
   }
  }
 }
}
